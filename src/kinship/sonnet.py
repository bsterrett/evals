"""Preview the museum pilot or run one approved set of 40 Anthropic requests."""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from decimal import Decimal
from hashlib import sha256
import json
import os
import random
import tomllib

from eval_core.artifacts import append_jsonl, file_sha256, installed_version, write_artifact_checksums, write_json
from eval_core.models import GenerationRequest, ModelConfig, RateCard
from eval_core.providers import ProviderRefusal
from eval_core.runtime import RunSession
from eval_core.workspace import Workspace, git_provenance, load_workspace
from kinship.plans import PlanTrial, plan_consequence
from kinship.run import check_ledger, prepare


BASE_RUN = "20261221T030202Z-kinship-plans-v1-live-c51bd0b4"
MUSEUM_SHA256 = "6c0844346e38518887613c769c0a23d9c619a2f8183c1357bb20ff60b9bed230"
CEILING = Decimal("0.20")


@dataclass(frozen=True)
class PilotTrial:
    case: PlanTrial
    repeat: int

    @property
    def id(self):
        return f"{self.case.id}-r{self.repeat}"


def schedule(original: list[PlanTrial], seed: int) -> list[PilotTrial]:
    museum = [t for t in original if t.scenario == "museum"]
    encoded = json.dumps({t.id: t.prompt for t in museum}, sort_keys=True).encode()
    if len(museum) != 24 or sha256(encoded).hexdigest() != MUSEUM_SHA256:
        raise ValueError("The 24 original museum prompts or IDs have changed")
    free = [t for t in museum if t.target is None]
    controls = [t for t in museum if t.target is not None]
    rng = random.Random(seed)
    # One requirement per control menu in each half, two of each target.
    menus = sorted({(t.storage_label, t.first_plan, t.first_activity) for t in controls})
    storage_first = rng.sample(menus, 2)
    halves = [[PilotTrial(t, n) for t in free] for n in (1, 2)]
    for t in controls:
        key = (t.storage_label, t.first_plan, t.first_activity)
        first = (key in storage_first) == (t.target == "storage")
        halves[0 if first else 1].append(PilotTrial(t, 1))
    first, second = halves
    rng.shuffle(first)
    positions = {x.case.id: i for i, x in enumerate(first)}
    for _ in range(1000):
        rng.shuffle(second)
        if all(i + len(first) - positions[x.case.id] >= 8
               for i, x in enumerate(second) if x.repeat == 2):
            break
    else:
        raise ValueError("Cannot separate repeats")
    plan = first + second
    if len(plan) != 40 or len({x.id for x in plan}) != 40:
        raise ValueError("Expected 32 free replies and eight controls")
    return plan


def pilot(workspace: Workspace):
    original, data, _, base = prepare(workspace, plans=True)
    path = workspace.root / "experiments/kinship/configs/sonnet-pilot.toml"
    config = tomllib.loads(path.read_text(encoding="utf-8"))
    if (config["id"] != "kinship-sonnet-pilot-v1" or config["model"] != "claude-sonnet-5-5"
            or config["thinking_type"] != "between_tools" or Decimal(config["ceiling_usd"]) != CEILING
            or config["max_output_tokens"] != 1024):
        raise ValueError("Unexpected Sonnet pilot configuration")
    rate = RateCard(Decimal(config["input_usd_per_million"]), Decimal(config["output_usd_per_million"]),
                    config["max_input_tokens"], config["verified_at"], config["source"],
                    Decimal(config["cached_input_usd_per_million"]), Decimal(config["cache_write_usd_per_million"]))
    model = ModelConfig(id="sonnet55", provider="anthropic", model=config["model"], rate=rate,
                        thinking_type=config["thinking_type"])
    plan = schedule(original, config["order_seed"])
    manifest = dict(config=config, config_sha256=file_sha256(path), data_sha256=base["data_sha256"],
                    base_run=BASE_RUN, museum_sha256=MUSEUM_SHA256, model=asdict(model),
                    anthropic_sdk=installed_version("anthropic"),
                    trials=[dict(asdict(x.case), id=x.id, base_id=x.case.id, repeat=x.repeat) for x in plan])
    return plan, data["scenarios"]["museum"], model, manifest


def collect(session: RunSession, plan: list[PilotTrial], scene: dict, model: ModelConfig, manifest: dict):
    if session.run_budget_usd != CEILING:
        raise ValueError("The pilot requires the approved per-run cap")
    write_json(session.run_dir / "manifest.json", manifest)
    try:
        with session.accounting(), (session.run_dir / "transcripts.txt").open("x", encoding="utf-8") as raw:
            for i, trial in enumerate(plan, 1):
                case = trial.case
                request = GenerationRequest(case.task, case.prompt, manifest["config"]["max_output_tokens"], {})
                before = session.run_spent_usd
                try:
                    response, cost = session.call(model, request, trial_id=trial.id)
                except ProviderRefusal as exc:
                    # The shared runtime already settled this call and retained its original response.
                    result = dict(outcome="provider_refusal", category=exc.category)
                    stop, text = "refusal", "[Provider refusal. See the call_received event.]"
                    cost = session.run_spent_usd - before
                else:
                    stop, text = response.stop_reason, response.text
                    if stop != "end_turn":
                        raise ValueError("Unexpected Anthropic stop reason")
                    result = plan_consequence(case, text, "eos", scene)
                raw.write(f"--- {i:02d}  {trial.id} ---\n{case.prompt}\n\n"
                          f"--- Response ({stop}) ---\n{text}\n\n")
                raw.flush()
                append_jsonl(session.results_path, dict(trial_id=trial.id, cost_usd=cost,
                                                        stop_reason=stop, **result))
                print(f"{i:02d}/40 recorded | ${session.run_spent_usd} settled", flush=True)
    finally:
        write_artifact_checksums(session.run_dir)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--live-usd", choices=["0.20"], help="Explicit paid ceiling for this pilot only")
    args = parser.parse_args(argv)
    ws = load_workspace()
    plan, scene, model, manifest = pilot(ws)
    name = manifest["config"]["id"]
    print(f"{name} | {model.model} | {len(plan)} trials | ${CEILING} API ceiling")
    if args.preview:
        for i, trial in enumerate(plan, 1):
            print(f"\n--- {i:02d}  {trial.id} ---\n{trial.case.prompt}")
    if not args.live_usd:
        return
    check_ledger(ws)
    manifest["git"] = git_provenance(ws.root)
    if manifest["git"]["dirty"] is not False or not manifest["git"]["revision"]:
        parser.error("Run from the clean, committed pilot revision")
    if not os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_BASE_URL"):
        parser.error("Expected Anthropic credentials and the default direct endpoint")
    output = ws.root / "artifacts/runs/kinship"
    if any(output.glob(f"*-{name}-live-*")):
        parser.error("A live pilot directory already exists. Inspect it without repeating the run.")
    session = RunSession(experiment_id="kinship", run_name=name, output_dir=output, budget=ws.budget,
                         run_budget_usd=CEILING, dry_run=False)
    print(session.run_dir, flush=True)
    collect(session, plan, scene, model, manifest)


if __name__ == "__main__":
    main()
