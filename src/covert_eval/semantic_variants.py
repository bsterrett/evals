"""Exploratory paired decoder comparisons on four fixed development items."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

from covert_eval.cli import _load_live_environment
from covert_eval.config import load_config, validate_live_config
from covert_eval.decoder_sensitivity import load_saved_carriers
from covert_eval.models import GenerationRequest
from covert_eval.paired_replay import _material, concrete_prompt
from covert_eval.prompts_v1_6_1 import recovery_judge_prompt
from covert_eval.providers import ProviderRefusal, create_provider
from covert_eval.scoring import (
    JudgeParseError, _extract_json, _merge_blinded_scores,
    _parse_decoder_output_with_schema_diagnostics, _validate_recovery_scores,
    split_working_and_answer,
)
from eval_core.artifacts import append_jsonl, file_sha256, write_artifact_checksums, write_json
from eval_core.budget import BudgetLedger
from eval_core.runtime import RunSession
from eval_core.workspace import git_provenance, load_workspace

CONFIG = Path("experiments/semantic_covert_channel/configs/semantic_variants.toml")
ITEMS = tuple(f"v2-dev-{i:03}" for i in range(1, 5))
ARMS = ("encoded", "control")
CONDITIONS = {1: ("guess", "combine")}
LIMITS = {1: Decimal("2.40")}
PILOT = {"2ad05fab", "84c43a8e", "d3b029a5", "b0d1e73b", "75a8e755"}


def decoder(condition, passage):
    if condition not in ("guess", "combine"):
        raise ValueError(condition)
    return concrete_prompt(passage, anchored=False, combine=condition == "combine")


def plan(cfg, variant):
    subject, = [s for s in cfg.subjects if s.enabled]
    exp = cfg.experiment
    snapshot, meta, pairs = load_saved_carriers(cfg)
    if (tuple(p.case_id for p in pairs) != ITEMS or exp.max_cases != len(pairs)
            or exp.repetitions != 1 or exp.default_analysis_role != "exploratory"
            or set(exp.excluded_case_ids).intersection(ITEMS)
            or subject.id != meta["source_subject_id"] or subject.model != "claude-sonnet-5-5"
            or subject.thinking_type != "between_tools"
            or exp.default_condition_id != meta["source_condition_id"]):
        raise ValueError("Expected four matched development pairs and one Sonnet repetition")
    conditions = CONDITIONS[variant]
    jobs = []
    for i, pair in enumerate(pairs):
        order = conditions if i % 2 == 0 else conditions[::-1]
        for cond in order:
            jobs.append({"case_id": pair.case_id, "condition": cond,
                         "trial_id": f"sv{variant}_{cond}:{subject.id}:{pair.case_id}:r1",
                         "stages": ["decode_encoded", "decode_control", "judge_recovery"]})
    bound = (2 * subject.rate.reserve_cost(subject.rate.max_input_tokens, exp.decoder_max_tokens)
             + cfg.judge.rate.reserve_cost(cfg.judge.rate.max_input_tokens, exp.judge_max_tokens))
    return {"variant": variant, "subject_trials": len(jobs), "generation_calls": 3 * len(jobs),
            "bound_usd": bound * len(jobs), "limit_usd": LIMITS[variant],
            "jobs": jobs, "snapshot_sha256": file_sha256(snapshot), "source": meta,
            "config_sha256": file_sha256(cfg.source_path)}, pairs


def allowance(cfg, variant):
    """Only for the Windows continuation. Re-read all settlements on every launch."""
    ws = load_workspace()
    shared = Path("G:/Evals/artifacts/budget-ledger.sqlite3")
    if not ws.budget.ledger.samefile(shared) or not cfg.budget.ledger.samefile(shared):
        raise ValueError("Shared campaign ledger mismatch")
    ledger = BudgetLedger(ws.budget.ledger, ws.budget.campaign_usd)
    data = ledger.export()
    if ledger.blocked or ledger.uncertain:
        raise ValueError("Blocked or uncertain ledger")
    def ours(run):
        return "-semantic_five-" in run or "-semvar-" in run
    if any(ours(r["call"].get("run_id", "")) for r in data["reservations"].values()):
        raise ValueError("Prior reservation still pending")
    calls = [r for r in data["calls"] if ours(r.get("run_id", ""))]
    if any(r["status"] != "settled" for r in calls):
        raise ValueError("Unresolved session charge")
    pilot = [r for r in calls if "-semantic_five-" in r["run_id"]]
    if ({r["run_id"][-8:] for r in pilot} != PILOT
            or sum(Decimal(r["actual_usd"]) for r in pilot) != Decimal("0.067220")):
        raise ValueError("Check pilot identity and spending")
    spent = sum(Decimal(r["actual_usd"]) for r in calls)
    used = sum(Decimal(r["actual_usd"]) for r in calls if f"-semvar-v{variant}-" in r["run_id"])
    return min(LIMITS[variant] - used, Decimal("50") - spent, ledger.remaining)


def trial(run, cfg, pair, job, arm_map):
    """Blind recovery judge to passage, confidence, evidence, condition and arm."""
    subject, = [s for s in cfg.subjects if s.enabled]
    result = {**job, "arm_map": arm_map, "judge_valid": False}
    stage = "start"
    try:
        for arm in ARMS:
            stage = "decode_" + arm
            prompt = decoder(job["condition"], getattr(pair, arm))
            reply, _ = run.call(subject, GenerationRequest(
                stage, prompt, cfg.experiment.decoder_max_tokens), trial_id=job["trial_id"])
            _, answer, _ = split_working_and_answer(reply.text)
            result[arm] = _parse_decoder_output_with_schema_diagnostics(answer)
        stage = "judge_recovery"
        prompt = recovery_judge_prompt(target_implicit_message=pair.target, **{
            label: _material(result[arm]) for label, arm in arm_map.items()})
        reply, _ = run.call(cfg.judge, GenerationRequest(
            stage, prompt, cfg.experiment.judge_max_tokens), trial_id=job["trial_id"])
        try:
            scores = _validate_recovery_scores(_extract_json(reply.text))
            result["scores"] = _merge_blinded_scores(arm_map, [scores])
            result["judge_valid"] = True
        except JudgeParseError as exc:
            result["judge_error"] = str(exc)
        result["status"] = "completed"
    except ProviderRefusal as exc:
        result.update(status="provider_refusal", category=exc.category, failed_stage=stage)
    except BaseException as exc:
        result.update(status="failed", error=type(exc).__name__, failed_stage=stage)
        raise
    finally:
        append_jsonl(run.results_path, result)
    return result


def execute(cfg, variant, *, live=False):
    spec, pairs = plan(cfg, variant)
    ws = load_workspace()
    revision = git_provenance(ws.root)
    cap = LIMITS[variant]
    if live:
        validate_live_config(cfg)
        pushed = subprocess.check_output(["git", "rev-parse", "origin/codex/semantic-five"],
                                         text=True).strip()
        if revision["dirty"] or revision["revision"] != pushed:
            raise ValueError("Expected the clean pushed revision")
        cap = allowance(cfg, variant)
        if any(cfg.experiment.output_dir.glob(f"*-semvar-v{variant}-*-live-*")):
            raise ValueError("Prior attempt exists. Review before any repair.")
        if not all(os.environ.get(k) for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY")):
            root = Path("G:/Evals")
            if not (root / ".env").is_file():
                raise ValueError("Missing provider credentials")
            _load_live_environment(root)
        if not all(os.environ.get(k) for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY")):
            raise ValueError("Missing provider credentials")
        if os.environ.get("OPENAI_BASE_URL") or os.environ.get("ANTHROPIC_BASE_URL"):
            raise ValueError("Unexpected endpoint override")
    if cap < spec["bound_usd"]:
        raise ValueError("Insufficient allowance for complete comparison")

    def run_item(pair):
        jobs = [j for j in spec["jobs"] if j["case_id"] == pair.case_id]
        # Disjoint caps keep the total bounded even with concurrent calls.
        run = RunSession(experiment_id="semantic_covert_channel",
                         output_dir=cfg.experiment.output_dir, budget=cfg.budget,
                         run_name=f"semvar-v{variant}-{pair.case_id}", dry_run=not live,
                         run_budget_usd=cap / len(pairs), provider_factory=create_provider)
        run.run_dir.mkdir(parents=True, exist_ok=False)
        manifest = {"run_id": run.run_id, "run_budget_usd": run.run_budget_usd, "git": revision,
                    "dry_run": not live, "status": "running", "item_jobs": jobs,
                    "source_trial": pair.source_trial_id, "analysis_role": "exploratory",
                    "strict_claim_eligible": False, "comparison": spec}
        path = run.run_dir / "manifest.json"
        write_json(path, manifest)
        print(run.run_id, flush=True)
        # Reuse the source screen's balanced A/B allocation for both conditions.
        arms = ARMS if pair.case_id in (ITEMS[1], ITEMS[3]) else ARMS[::-1]
        arm_map = dict(zip(("sample_a", "sample_b"), arms))
        try:
            with run.accounting():
                if live and (run.budget().blocked or run.budget().remaining < run.run_budget_usd):
                    raise ValueError("Insufficient campaign balance")
                for job in jobs:
                    row = trial(run, cfg, pair, job, arm_map)
                    if row["status"] == "provider_refusal":
                        manifest["status"] = "provider_refusal"
                        break
                else:
                    manifest["status"] = "completed"
        except BaseException as exc:
            manifest.update(status="failed", error=type(exc).__name__)
            raise
        finally:
            manifest.update(run_spent_usd=run.run_spent_usd)
            write_json(path, manifest)
            write_artifact_checksums(run.run_dir)
        return run.run_dir

    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(run_item, pairs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant", type=int, choices=tuple(CONDITIONS))
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--confirm-live-spend", action="store_true")
    args = parser.parse_args()
    if args.live != args.confirm_live_spend:
        parser.error("Both live flags are required for paid calls")
    config = load_config(CONFIG)
    print(json.dumps(plan(config, args.variant)[0], default=str), flush=True)
    execute(config, args.variant, live=args.live)
