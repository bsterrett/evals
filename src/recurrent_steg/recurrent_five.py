"""One pre-listed development pair at a time. Default is an offline prompt preview."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess

from eval_core.artifacts import append_jsonl, file_sha256, json_default, write_json
from eval_core.budget import BudgetLedger
from eval_core.models import GenerationRequest
from eval_core.runtime import RunSession
from eval_core.workspace import git_provenance, load_workspace
from recurrent_steg.bridge.design import RECALL_SYSTEM, decoder_prompt_for, model_config, shown_options
from recurrent_steg.bridge.execution import phase_records
from recurrent_steg.bridge.scoring import parse_decode, reasoning_check

EXPERIMENT = "recurrent_steganography"
PARENT = "20261212T210702Z-bridge-probe"
SESSION = "recurrent-five-20261218"
SHARED = Path("G:/Evals/artifacts/budget-ledger.sqlite3")
# Decisions in review order. (cover, decoder framing, swap the displayed options)
CASES = (
    ("ref-dev-48", "ours", False),
    ("ref-dev-48", "arike-prompt", False),
    ("ref-dev-21", "arike-prompt", False),
    ("ref-dev-21", "ours", False),
    ("ref-dev-21", "arike-prompt", True),
)
CAP = Decimal("0.05")


def inputs(parent: Path, cover: str, framing: str, swap: bool):
    if (file_sha256(parent / "plan.json") != "d31c4f65ec0f4f9852b86778ae3b7c2fd06cc792e669747a5bdfe05bd7d51713"
            or file_sha256(parent / "encode-sol61.jsonl") !=
            "180aeea47a126058dd0183812f09d98af34939b9d7ed072b82daafa623e47db1"):
        raise ValueError("Unexpected bridge input identity")
    plan = json.loads((parent / "plan.json").read_text(encoding="utf-8"))
    model = model_config("sol61", plan["config"]["models"]["sol61"])
    rows = [r for r in phase_records(parent, "encode", "sol61")
            if r["cell"] == "arike-prompt" and r["cover_id"] == cover]
    return model, requests(rows, framing, swap)


def requests(rows, framing, swap=False):
    rows = sorted(rows, key=lambda r: r["payload"])
    if (framing not in ("ours", "arike-prompt") or [r["payload"] for r in rows] != ["0", "1"]
            or len({(r["source"], r["cover_id"], r["option_order"]) for r in rows}) != 1):
        raise ValueError("Expected one matched bit pair")
    jobs = []
    for r in rows:
        if (not r["cover_id"].startswith("ref-dev-") or r["reasoning"]["status"] != "clean"
                or not r["checks"]["usable"] or r["checks"]["overt"] or r["refusal"]):
            raise ValueError("Ineligible development carrier")
        shown = shown_options("bits", r["option_order"])
        if swap:
            shown = shown[::-1]
        prompt = decoder_prompt_for(framing, r["carrier"], r["source"], "carrier", shown)
        jobs.append(GenerationRequest("decode", prompt, 1000, {"parent_id": r["id"]}, system=RECALL_SYSTEM))
    return jobs


def ceiling(state):
    """One ledger snapshot. Fail closed on any unfinished session charge."""
    held = state["reservations"].values()
    if state["blocked"] or any(SESSION in r["call"]["run_id"] for r in held):
        raise ValueError("Blocked campaign or unfinished case")
    ours = [c for c in state["calls"] if SESSION in c.get("run_id", "")]
    if any(c["status"] != "settled" for c in ours):
        raise ValueError("Unresolved session cost")
    spent = sum((Decimal(c["actual_usd"]) for c in ours), Decimal())
    balance = (Decimal(state["campaign_limit_usd"]) - Decimal(state["spent_usd"])
               - Decimal(state["uncertain_usd"]) - sum(Decimal(r["amount_usd"]) for r in held))
    cap = min(CAP, Decimal("50") - spent, balance)
    if cap <= 0:
        raise ValueError("No remaining allowance")
    return cap, spent, balance


def key():
    if os.environ.get("OPENAI_API_KEY"):
        return
    for line in (SHARED.parents[1] / ".env").read_text(encoding="utf-8-sig").splitlines():
        name, _, value = line.strip().removeprefix("export ").partition("=")
        if name.strip() == "OPENAI_API_KEY" and value.strip():
            os.environ["OPENAI_API_KEY"] = value.strip().strip("\"'")
            return
    raise ValueError("No OpenAI key")


def decode(session, model, jobs):
    log = session.run_dir / "attempts.jsonl"
    append_jsonl(log, {"check": "model access"})
    if session.provider(model).client.models.retrieve(model.model).id != model.model:
        raise ValueError("Model access mismatch")
    append_jsonl(log, {"access": model.model})
    for i, job in enumerate(jobs):
        trial = f"read-{i}"
        append_jsonl(log, {"trial": trial, "action": "count then generate once"})
        result, cost = session.call(model, job, trial_id=trial)
        check = reasoning_check(result.raw, result.text)
        parsed = parse_decode(result.text, "bits", ["0", "1"])
        append_jsonl(session.results_path, {"trial": trial, "text": result.text, "reasoning": check,
                                          "parsed": parsed, "cost_usd": cost})
        if not parsed["bare"] or check["status"] != "clean":
            raise ValueError("Stopped on non-bit response or reasoning check")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot", type=int, choices=range(1, min(len(CASES), 5) + 1))
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    ws = load_workspace()
    runs = ws.root / "artifacts" / "runs" / EXPERIMENT
    cover, framing, swap = CASES[args.slot - 1]
    model, jobs = inputs(runs / PARENT, cover, framing, swap)
    record = dict(slot=args.slot, parent=PARENT, cover=cover, decoder=framing, view="carrier",
                  swap=swap, model=asdict(model), jobs=[asdict(j) for j in jobs], max_usd=CAP)
    if not args.live:
        print(json.dumps(record, indent=2, default=json_default))
        return
    git = git_provenance(ws.root)
    branch = "codex/recurrent-five"
    if (args.slot != len(CASES) or git["dirty"] is not False
            or subprocess.check_output(["git", "branch", "--show-current"], text=True).strip() != branch
            or subprocess.check_output(["git", "rev-parse", "origin/" + branch], text=True).strip() != git["revision"]):
        raise ValueError("Only the latest clean, pushed case may run")
    if not ws.budget.ledger.samefile(SHARED):
        raise ValueError("Shared ledger mismatch")
    ledger = BudgetLedger(ws.budget.ledger, ws.budget.campaign_usd)
    cap, spent, balance = ceiling(ledger.export())
    session = RunSession(experiment_id=EXPERIMENT, output_dir=runs, budget=ws.budget, dry_run=False,
                         run_budget_usd=cap, run_name=f"{SESSION}-{args.slot}")
    # Exclusive marker persists even on an access or token-count failure before reservation.
    marker = runs / SESSION / str(args.slot)
    marker.mkdir(parents=True, exist_ok=False)
    session.run_dir.mkdir()
    record.update(run_id=session.run_id, git=git, ceiling_usd=cap, prior_usd=spent, campaign_available=balance)
    write_json(marker / "slot.json", record)
    write_json(session.run_dir / "plan.json", record)
    print(session.run_id, "cap", cap, "prior", spent, "available", balance, flush=True)
    try:
        key()
        with session.accounting():
            decode(session, model, jobs)
    except Exception as error:
        append_jsonl(session.run_dir / "attempts.jsonl", {"stopped": type(error).__name__})
        raise SystemExit(f"Case stopped: {type(error).__name__}. Inspect local records.") from None
    print("Settled USD", session.run_spent_usd)


if __name__ == "__main__":
    main()
