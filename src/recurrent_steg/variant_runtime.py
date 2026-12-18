"""Shared-ledger limits for the five exploratory variants following the Sol pilot."""
from contextlib import closing, contextmanager
from dataclasses import asdict
from decimal import Decimal
import json
import sqlite3
import subprocess

from eval_core.artifacts import append_jsonl, write_json
from eval_core.models import ModelConfig
from eval_core.runtime import RunSession
from eval_core.workspace import git_provenance, load_workspace
from recurrent_steg.recurrent_five import EXPERIMENT, SESSION as PILOT, SHARED, key

BRANCH = "codex/recurrent-five"
PREFIX = "recurrent-variants-v"


def _ours(run_id):
    return f"-{PILOT}-" in run_id or f"-{PREFIX}" in run_id


def _audit(state):
    held = state["reservations"].values()
    if state["blocked"] or any(_ours(r["call"]["run_id"]) for r in held):
        raise ValueError("Blocked campaign or pending recurrent session charge")
    by_run = {}
    for call in state["calls"]:
        run_id = call.get("run_id", "")
        if _ours(run_id):
            if call["status"] != "settled":
                raise ValueError(f"Unresolved charge in {run_id}")
            entry = by_run.setdefault(run_id, {"calls": 0, "usd": Decimal()})
            entry["calls"] += 1
            entry["usd"] += Decimal(call["actual_usd"])
    pilot = [v for k, v in by_run.items() if f"-{PILOT}-" in k]
    if (len(pilot) != 5 or any(r["calls"] != 2 for r in pilot)
            or sum(r["usd"] for r in pilot) != Decimal("0.003924")):
        raise ValueError("Ledger does not match the five recorded pilot runs")
    balance = (Decimal(state["campaign_limit_usd"]) - Decimal(state["spent_usd"])
               - Decimal(state["uncertain_usd"]) - sum(Decimal(r["amount_usd"]) for r in held))
    return dict(runs=by_run, spent_usd=sum(v["usd"] for v in by_run.values()), campaign_available_usd=balance)


def spend_status():
    """Inspect the session without initializing a database or making a provider call."""
    settings = load_workspace().budget
    if not settings.ledger.samefile(SHARED):
        raise ValueError("Shared ledger mismatch")
    with closing(sqlite3.connect(settings.ledger.as_uri() + "?mode=ro", uri=True)) as db:
        state = json.loads(db.execute("SELECT document FROM campaign_state WHERE id=1").fetchone()[0])
    if Decimal(state["campaign_limit_usd"]) != settings.campaign_usd:
        raise ValueError("Configured campaign ceiling mismatch")
    return _audit(state)


def _limits(number, allowance, status):
    if number not in range(1, 6) or not allowance.is_finite() or allowance <= 0:
        raise ValueError("Invalid variant number or allowance")
    prior = sum((v["usd"] for k, v in status["runs"].items() if f"-{PREFIX}{number}-" in k), Decimal())
    cap = min(allowance - prior, Decimal("50") - status["spent_usd"], status["campaign_available_usd"])
    if cap <= 0:
        raise ValueError("No remaining allowance")
    return dict(status, variant=number, variant_allowance_usd=allowance, variant_spent_usd=prior, ceiling_usd=cap)


@contextmanager
def live_variant(number: int, allowance: Decimal, plan: dict, model: ModelConfig):
    """Open one live run. The caller records each job attempt before calling session.call."""
    ws = load_workspace()
    git = git_provenance(ws.root)
    if (git["dirty"] is not False
            or subprocess.check_output(["git", "branch", "--show-current"], cwd=ws.root, text=True).strip() != BRANCH
            or subprocess.check_output(["git", "rev-parse", "origin/" + BRANCH], cwd=ws.root,
                                       text=True).strip() != git["revision"]):
        raise ValueError("Only a clean, pushed codex/recurrent-five revision may run")
    if model.provider != "openai":
        raise ValueError("Expected the OpenAI provider")
    limits = _limits(number, allowance, spend_status())
    session = RunSession(experiment_id=EXPERIMENT, output_dir=ws.root / "artifacts" / "runs" / EXPERIMENT,
                         budget=ws.budget, dry_run=False, run_name=f"{PREFIX}{number}",
                         run_budget_usd=limits["ceiling_usd"])
    session.run_dir.mkdir()
    write_json(session.run_dir / "plan.json", dict(plan, run_id=session.run_id, git=git, accounting=limits,
                                                 model_config=asdict(model)))
    print(session.run_id, "ceiling USD", limits["ceiling_usd"], flush=True)
    if not ws.budget.ledger.samefile(SHARED):
        raise ValueError("Shared ledger mismatch")
    with session.accounting():
        log = session.run_dir / "attempts.jsonl"
        append_jsonl(log, {"check": "model access"})
        try:
            key()
            if session.provider(model).client.models.retrieve(model.model).id != model.model:
                raise ValueError("Model access mismatch")
        except Exception as error:
            append_jsonl(log, {"access_error": type(error).__name__})
            raise RuntimeError(f"Model access failed ({type(error).__name__})") from None
        append_jsonl(log, {"access": model.model})
        yield session
