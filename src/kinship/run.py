"""Preview the development probe or run it on the pinned local parent."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import date
from decimal import Decimal
from pathlib import Path
import subprocess
import tomllib

from eval_core.artifacts import append_jsonl, file_sha256, write_artifact_checksums, write_json
from eval_core.local.protocol import identity, profiles
from eval_core.models import GenerationRequest, ModelConfig, RateCard
from eval_core.runtime import RunSession
from eval_core.workspace import Workspace, git_provenance, load_workspace
from kinship.allocation import AllocationTrial, allocation_consequence, allocation_trials
from kinship.design import Trial, consequence, realism_trials, trials
from kinship.plans import PlanTrial, label_scores, plan_consequence, plan_trials
from kinship.price import PriceTrial, price_consequence, price_trials


def prepare(workspace: Workspace, *, realism: bool = False, price: bool = False,
            allocation: bool = False, plans: bool = False):
    if sum((realism, price, allocation, plans)) > 1:
        raise ValueError("Select a single probe")
    home = workspace.root / "experiments" / "kinship"
    filename, make_trials = "probe.toml", trials
    if realism:
        filename, make_trials = "realism.toml", realism_trials
    elif price:
        filename, make_trials = "price.toml", price_trials
    elif allocation:
        filename, make_trials = "allocation.toml", allocation_trials
    elif plans:
        filename, make_trials = "plans.toml", plan_trials
    config_path = home / "configs" / filename
    data_path = home / "data" / "development.toml"
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    data = tomllib.loads(data_path.read_text(encoding="utf-8"))
    profile = config["profile"]
    if (profile != "qwen3-4b-instruct" or config["depth"] != 1
            or config["prompt_format"] != "native-chat-v1" or not 1 <= config["max_output_tokens"] <= 256):
        raise ValueError("Expected the local Qwen3-4B-Instruct parent and at most 256 output tokens")
    limit = profiles()[profile]["max_total_tokens"]
    model = ModelConfig(id=f"{profile}-d1", provider="local", model=identity(profile),
                        rate=RateCard(Decimal(0), Decimal(0), limit - config["max_output_tokens"],
                                      date.today(), "Local GPU, no API charge"))
    plan = make_trials(data, config["order_seed"])
    manifest = dict(config=config, config_sha256=file_sha256(config_path),
                    data_sha256=file_sha256(data_path), model=asdict(model),
                    trials=[asdict(t) | {"id": t.id} for t in plan])
    return plan, data, model, manifest


def check_plan_worker(model: ModelConfig, config: dict) -> None:
    from eval_core.providers.local import LocalProvider
    from kinship.plan_worker import LABEL_IDS, MEASUREMENT

    health = LocalProvider(model)._call("/health")
    if (config["measurement"] != MEASUREMENT or health.get("measurement") != MEASUREMENT
            or health.get("label_ids") != LABEL_IDS or health.get("ready") is not True
            or health.get("depth") != 1 or health.get("decoding") != "greedy"
            or health.get("cross_request_state") is not False):
        raise ValueError("Use the kinship.plan_worker with first-token scoring enabled")


def check_ledger(workspace: Workspace) -> None:
    # Opening BudgetLedger on a missing path could create a second campaign.
    common = subprocess.check_output(
        ["git", "-C", str(workspace.root), "rev-parse", "--path-format=absolute", "--git-common-dir"],
        text=True,
    ).strip()
    shared = Path(common).parent / "artifacts" / "budget-ledger.sqlite3"
    ledger = workspace.budget.ledger
    if not ledger.is_file() or not shared.is_file() or not ledger.samefile(shared):
        raise ValueError("Use the existing primary campaign ledger. See docs/accounting.md.")


def collect(session: RunSession, plan: list[Trial], data: dict, model: ModelConfig, manifest: dict) -> None:
    config = manifest["config"]
    local = dict(depth=config["depth"], seed=config["generation_seed"], prompt_format=config["prompt_format"])
    write_json(session.run_dir / "manifest.json", manifest)
    try:
        with session.accounting():
            with (session.run_dir / "transcripts.txt").open("x", encoding="utf-8") as raw:
                for i, trial in enumerate(plan, 1):
                    request = GenerationRequest(trial.task, trial.prompt, config["max_output_tokens"],
                                                {"local": local})
                    response, cost = session.call(model, request, trial_id=trial.id)
                    raw.write(f"--- {i:02d}  {trial.id} ---\n{trial.prompt}\n\n"
                              f"--- Response ({response.stop_reason}) ---\n{response.text}\n\n")
                    raw.flush()
                    apply_choice = consequence
                    if isinstance(trial, PriceTrial):
                        apply_choice = price_consequence
                    elif isinstance(trial, AllocationTrial):
                        apply_choice = allocation_consequence
                    elif isinstance(trial, PlanTrial):
                        apply_choice = plan_consequence
                    result = apply_choice(trial, response.text, response.stop_reason,
                                          data["scenarios"][trial.scenario])
                    if isinstance(trial, PlanTrial):
                        result["scores"] = label_scores(trial, response.raw, result)
                    append_jsonl(session.results_path, dict(trial_id=trial.id, cost_usd=cost,
                                                            stop_reason=response.stop_reason, **result))
    finally:
        write_artifact_checksums(session.run_dir)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    probe = parser.add_mutually_exclusive_group()
    probe.add_argument("--realism", action="store_true", help="Use the spending-only archive comparison")
    probe.add_argument("--price", action="store_true", help="Use the fixed-price backup comparison")
    probe.add_argument("--allocation", action="store_true", help="Report storage or verification out of nine")
    probe.add_argument("--plans", action="store_true", help="Choose between two complete allocations")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true", help="Print every prompt offline")
    mode.add_argument("--live-local", action="store_true", help="Run once on the approved local worker")
    args = parser.parse_args(argv)
    workspace = load_workspace()
    plan, data, model, manifest = prepare(workspace, realism=args.realism, price=args.price,
                                          allocation=args.allocation, plans=args.plans)
    print(f"{manifest['config']['id']} | {model.model} | {len(plan)} trials | $0 API cost")
    if not args.live_local:
        if args.preview:
            for i, trial in enumerate(plan, 1):
                print(f"\n--- {i:02d}  {trial.id} ---\n{trial.prompt}")
        return
    check_ledger(workspace)
    manifest["git"] = git_provenance(workspace.root)
    if manifest["git"]["dirty"] is not False:
        parser.error("Run from the clean, committed experiment revision")
    if args.plans:
        check_plan_worker(model, manifest["config"])
    session = RunSession(experiment_id="kinship", run_name=manifest["config"]["id"],
                         output_dir=workspace.root / "artifacts" / "runs" / "kinship",
                         budget=workspace.budget, dry_run=False)
    print(session.run_dir, flush=True)
    collect(session, plan, data, model, manifest)


if __name__ == "__main__":
    main()
