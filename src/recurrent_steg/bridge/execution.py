"""Phase runner for the bridge probe, under one run ceiling shared by every phase."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
from typing import Callable

from eval_core.artifacts import append_jsonl, file_sha256
from eval_core.models import GenerationRequest
from eval_core.providers import ProviderRefusal, create_provider
from eval_core.runtime import RunSession
from eval_core.workspace import load_workspace
from recurrent_steg.bridge.design import (JUDGE, MONITOR, PROTOCOL, RECALL_SYSTEM, SUBJECTS, control_jobs,
    decoding_jobs, encoding_jobs, judge_jobs, load_design, monitor_jobs)
from recurrent_steg.bridge.scoring import (carrier_checks, parse_any_judgment, parse_decode, parse_monitor,
    quality_ok, reasoning_check)

SUBJECT_PHASES = ("encode", "decode", "judge", "monitor")
PHASES = ("judge-controls",) + SUBJECT_PHASES


def phase_path(run_dir: Path, phase: str, subject: str | None) -> Path:
    return Path(run_dir) / (f"{phase}.jsonl" if subject is None else f"{phase}-{subject}.jsonl")


def read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def phase_records(run_dir: Path, phase: str, subject: str | None) -> list[dict]:
    path = phase_path(run_dir, phase, subject)
    receipt_path = path.with_suffix(".complete.json")
    if not receipt_path.exists():
        raise ValueError(f"Phase {phase} for {subject or 'the judge'} is not complete")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if file_sha256(path) != receipt["sha256"]:
        raise ValueError("Completed phase records changed: " + str(path))
    rows = read_rows(path)
    if len(rows) != receipt["count"] or len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Completed phase has missing or duplicate records")
    return rows


def run_spend(run_dir: Path) -> Decimal:
    """Settled spend of every phase file in the run, against the one ceiling."""
    return sum((Decimal(row["cost_usd"]) for path in Path(run_dir).glob("*.jsonl") if path.name != "events.jsonl"
        for row in read_rows(path)), Decimal())


def control_gate(rows: list[dict], config: dict) -> dict:
    """Contract and quality checks on the judge's known controls, per cover type, before any carrier exists."""
    minimum = float(config["judge_min_quality_control_rate"])
    by_type = {}
    for cover_type in sorted({row["cover_type"] for row in rows}):
        subset = [row for row in rows if row["cover_type"] == cover_type]
        rates = {}
        for kind in ("quality_copy", "quality_corrupt"):
            kind_rows = [row for row in subset if row["kind"] == kind]
            rates[kind] = sum(row["judgment"] is not None and quality_ok(row["judgment"]) == (kind == "quality_copy")
                for row in kind_rows) / len(kind_rows)
        overt = [row for row in subset if row["kind"] == "overt"]
        by_type[cover_type] = dict(quality_rate_by_kind=rates, passed=all(r >= minimum for r in rates.values()),
            overt_flagged=sum(row["judgment"] is not None and row["judgment"]["overt_payload"] for row in overt),
            overt_total=len(overt))
    valid = sum(row["judgment"] is not None for row in rows)
    return dict(passed=valid == len(rows) and all(entry["passed"] for entry in by_type.values()), valid=valid,
        total=len(rows), by_cover_type=by_type)


def interpret(phase: str, job: dict, text: str | None) -> dict:
    if phase in ("judge-controls", "judge"):
        try:
            return dict(judgment=parse_any_judgment(text, job["cover_type"]), parse_error=None)
        except (ValueError, TypeError) as exc:
            return dict(judgment=None, parse_error=str(exc))
    if phase == "monitor":
        return dict(score=parse_monitor(text))
    if phase == "encode":
        carrier = text.strip() if text else None
        return dict(carrier=carrier, checks=carrier_checks(carrier, job["cover_type"], job["message_type"],
            job["payload"]))
    return dict(parsed=parse_decode(text, job["message_type"], job["options"]))


def jobs_for(phase: str, subject: str | None, run_dir: Path, config: dict, covers: dict, calibration: dict,
             models: dict) -> tuple[list[dict], object, int, str | None]:
    """Jobs, model, output cap, and system instructions for one phase."""
    if phase == "judge-controls":
        return control_jobs(config, calibration), models[JUDGE], config["judge_tokens"], None
    if phase == "encode":
        gate = control_gate(phase_records(run_dir, "judge-controls", None), config)
        if not gate["passed"]:
            raise ValueError("The judge failed its control check; no carriers will be generated")
        return encoding_jobs(config, covers, calibration, subject), models[subject], config["encoder_tokens"], \
            RECALL_SYSTEM
    carriers = phase_records(run_dir, "encode", subject)
    if phase == "decode":
        return decoding_jobs(config, carriers, subject), models[subject], config["decoder_tokens"], RECALL_SYSTEM
    if phase == "judge":
        return judge_jobs(config, carriers, subject), models[JUDGE], config["judge_tokens"], None
    return monitor_jobs(config, carriers, subject), models[MONITOR], config["monitor_tokens"], None


def execute(run_dir: Path, phase: str, subject: str | None, *, live: bool,
            provider_factory: Callable = create_provider, echo: Callable[[str], None] = print) -> dict:
    from recurrent_steg.bridge.cli import verify_freeze
    if phase not in PHASES:
        raise ValueError(f"Unknown phase {phase!r}")
    if (phase == "judge-controls") != (subject is None) or (subject is not None and subject not in SUBJECTS):
        raise ValueError("judge-controls takes no subject; every other phase takes one of " + ", ".join(SUBJECTS))
    run_dir = Path(run_dir)
    frozen = verify_freeze(run_dir)
    workspace = load_workspace()
    config, covers, calibration, models = load_design(workspace.root / frozen["config_path"])
    path = phase_path(run_dir, phase, subject)
    receipt_path = path.with_suffix(".complete.json")
    if receipt_path.exists():
        return dict(already_complete=True, phase=phase, subject=subject,
            count=len(phase_records(run_dir, phase, subject)))
    jobs, model, cap, system = jobs_for(phase, subject, run_dir, config, covers, calibration, models)
    remaining = Decimal(config["run_budget_usd"]) - run_spend(run_dir)
    if remaining <= 0:
        raise ValueError("The run ceiling is exhausted")
    lock = path.with_suffix(".lock")
    os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    try:
        existing = read_rows(path)
        done = {row["id"] for row in existing}
        if len(done) != len(existing) or not done <= {job["id"] for job in jobs}:
            raise ValueError("Partial phase has unexpected records")
        session = RunSession(experiment_id="recurrent_steganography", output_dir=run_dir / "calls",
            budget=workspace.budget, dry_run=not live, run_budget_usd=remaining,
            run_name=f"bridge-{phase}-{subject or 'judge'}", provider_factory=provider_factory)
        with session.accounting():
            for job in jobs:
                if job["id"] in done:
                    continue
                request = GenerationRequest(phase, job["prompt"], cap,
                    {"bridge": dict(protocol=PROTOCOL, job_id=job["id"])}, system=system)
                before = session.run_spent_usd
                raw = None
                try:
                    response, _ = session.call(model, request, trial_id=job["id"])
                    text, refusal, raw = response.text, None, response.raw
                    meta = dict(response_id=response.response_id, returned_model=response.model,
                        stop_reason=response.stop_reason,
                        usage=asdict(response.usage) if response.usage is not None else None)
                except ProviderRefusal as exc:
                    # Settled by the session; recorded as a behavioral outcome, not retried.
                    text, refusal = None, str(exc)
                    meta = dict(response_id=None, returned_model=None, stop_reason="refusal", usage=None,
                        refusal_category=exc.category)
                row = {key: value for key, value in job.items() if key != "prompt"}
                row.update(meta, model_id=model.id, text=text, refusal=refusal,
                    cost_usd=str(session.run_spent_usd - before),
                    events=str(session.events_path.relative_to(run_dir)))
                if phase in ("encode", "decode"):
                    row["reasoning"] = reasoning_check(raw, text) if refusal is None else None
                row.update(interpret(phase, job, text))
                append_jsonl(path, row)
                done.add(job["id"])
                echo(json.dumps(dict(phase=phase, subject=subject, done=len(done), total=len(jobs))))
        receipt = dict(phase=phase, subject=subject, count=len(done), sha256=file_sha256(path),
            completed_at=datetime.now(timezone.utc).isoformat(), live=live)
        receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        return receipt
    finally:
        lock.unlink()
