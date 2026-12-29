"""Plan or exercise visual Hanoi studies. Only explicit live mode can spend."""

from __future__ import annotations

import argparse
from dataclasses import asdict, replace
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys

from eval_core.artifacts import (
    append_jsonl, file_sha256, installed_version, source_tree_fingerprint,
    write_artifact_checksums, write_json,
)
from eval_core.budget import BudgetExceeded, BudgetUncertain
from eval_core.models import GenerationRequest, GenerationResponse, ModelConfig, TokenUsage
from eval_core.providers import Provider, ProviderError, ProviderRefusal
from eval_core.providers.openai import OpenAIProvider
from eval_core.runtime import RunSession
from eval_core.workspace import git_provenance, load_workspace

from .board import distance, legal_moves, optimal_moves
from .color_count import STUDY as COLOR_COUNT_ID, disk_choices, load_color_count_design
from .design import MAX_BUDGET, Trial, inspect_response, load_design, load_rank_design, reasoning_status, request_for
from .factorial import BUDGET as FACTORIAL_BUDGET, STUDY as FACTORIAL_ID, load_factorial_design
from .factorial_analysis import analyze as analyze_factorial
from .move_history import STUDY as HISTORY_ID, history_games, load_history_design
from .one_turn import load_one_turn_design, oracle_solution, score_plan
from .ordered_gray import BUDGET as ORDERED_BUDGET, STUDY as ORDERED_ID, load_ordered_design
from .ordered_analysis import analyze as analyze_ordered
from .rank_repeat import STUDY as REPEAT_ID, load_rank_repeat_design, summarize_repeats
from .suppression import coverage, load_suppression_design
from .width import WidthTrial, load_width_design


class Oracle(Provider):
    """Offline smoke test. Reads the simulator, never the picture. Costs are illustrative."""

    def count_input_tokens(self, request: GenerationRequest) -> int:
        return 500 if request.image_png else 160

    def generate(self, request: GenerationRequest) -> GenerationResponse:
        if request.stage == "width":
            text = request.metadata["oracle_peg"]
        elif request.stage == "one-turn":
            text = oracle_solution(request.metadata["state"])
        else:
            state = request.metadata["state"]
            text = state if request.stage == "read" else optimal_moves(state)[0]
        thinking = 64 if request.stage == "permitted" else 0
        output = 8 * len(text.splitlines()) if request.stage == "one-turn" else 20 + thinking
        usage = TokenUsage(self.count_input_tokens(request), output)
        raw = {"oracle": True, "usage": {
            "input_tokens": usage.input_tokens, "output_tokens": usage.output_tokens,
            "total_tokens": usage.input_tokens + usage.output_tokens,
            "output_tokens_details": {"reasoning_tokens": thinking},
        }}
        return GenerationResponse(text, self.config.model, usage, None, "completed", "completed", raw)


class ProbeOpenAI(OpenAIProvider):
    """Route native Responses refusals through RunSession's known-charge refusal handling."""

    def generate(self, request: GenerationRequest) -> GenerationResponse:
        reply = super().generate(request)
        if reply.status == "completed" and reply.usage and reply.raw.get("error") is None:
            for item in reply.raw.get("output") or []:
                if item.get("type") == "message":
                    for part in item.get("content") or []:
                        if part.get("type") == "refusal":
                            return replace(reply, text=part.get("refusal") or "", stop_reason="refusal",
                                           operational_error="Provider declined this request")
        return reply


def provider(model: ModelConfig, *, dry_run: bool) -> Provider:
    return Oracle(model) if dry_run else ProbeOpenAI(model)


def save_image(directory: Path, request: GenerationRequest) -> str | None:
    if request.image_png is None:
        return None
    name = f"boards/{hashlib.sha256(request.image_png).hexdigest()}.png"
    path = directory / name
    path.parent.mkdir(exist_ok=True, parents=True)
    if not path.exists():
        path.write_bytes(request.image_png)
    return name


def compare_width(session: RunSession, trial: WidthTrial, config: dict) -> dict:
    """One observation without retries. Keep target and dimensions out of the model input."""
    request = trial.request(config)
    image = save_image(session.run_dir, request)
    request.metadata.update(board=image, view=trial.view, step=1, attempt=1)
    if session.dry_run:
        request.metadata["oracle_peg"] = trial.wider
    result = dict(trial_id=trial.id, model=trial.model.model, task="width", view=trial.view,
                  board=image, expected=trial.wider)
    try:
        reply, _ = session.call(trial.model, request, trial_id=trial.id)
    except ProviderRefusal:
        return dict(result, outcome="refusal")
    return dict(result, outcome=trial.inspect(reply), answer=reply.text,
                reasoning_tokens=reasoning_status(reply)[1])


def play(session: RunSession, trial: Trial, config: dict) -> dict:
    """Observe single requests as issued. Only a game may resample a turn."""
    state = trial.state
    game = trial.task == "game"
    limit = 2 * distance(state) if game else 1
    tries = 1 + config["game_retries"] if game else 1
    attempts = []
    for step in range(1, limit + 1):
        turn = request_for(trial, state, config)
        image = save_image(session.run_dir, turn)
        for attempt in range(1, tries + 1):
            # Local audit fields. OpenAI receives only the prompt, system text and optional PNG.
            request = replace(turn, metadata=dict(state=state, board=image, view=trial.view,
                                                  step=step, attempt=attempt))
            try:
                reply, _ = session.call(trial.model, request, trial_id=trial.id)
            except ProviderRefusal:
                outcome = "refusal"
                attempts.append({"state": state, "step": step, "attempt": attempt, "outcome": outcome})
                break
            if trial.task == "one-turn":
                status, count = reasoning_status(reply)
                if status == "zero":
                    score = score_plan(state, reply.text)
                else:
                    score = {"outcome": "reasoning" if status == "positive" else "unverified"}
                outcome = score["outcome"]
                attempts.append(dict(request.metadata, **score, answer=reply.text, reasoning_tokens=count))
                break
            outcome = inspect_response(trial.task, state, reply)
            attempts.append(dict(request.metadata, outcome=outcome, answer=reply.text,
                                 reasoning_tokens=reasoning_status(reply)[1]))
            if outcome != "reasoning":
                break
        if not game or outcome not in {"optimal", "detour"}:
            break
        state = legal_moves(state)[reply.text]
        if distance(state) == 0:
            outcome = "solved"
            break
    else:
        outcome = "move_limit"
    return dict(trial_id=trial.id, model=trial.model.model, task=trial.task, start=trial.state,
                view=trial.view, shortest=distance(trial.state), outcome=outcome, attempts=attempts)


def write_transcripts(session: RunSession) -> None:
    """Human-readable transcript with the actual stimuli and no grading information."""
    title = "Offline oracle walkthrough" if session.dry_run else "Visual Hanoi transcripts"
    lines = ["# " + title, "", session.run_id, ""]
    if session.events_path.is_file():
        for row in session.events_path.read_text(encoding="utf-8").splitlines():
            event = json.loads(row)
            if event["event"] == "call_started":
                meta = event["request_metadata"]
                lines += [f"## {event['trial_id']} · turn {meta['step']} · attempt {meta['attempt']}", ""]
                if event.get("system"):
                    lines += ["**System**", "", event["system"], ""]
                lines += ["**User**", "", event["prompt"], ""]
                if meta["board"]:
                    lines += [f"![Board]({meta['board']})", ""]
            elif event["event"] == "call_received":
                lines += ["**Reply**", ""]
                lines += ["    " + line for line in event["text"].splitlines()]
                raw = event["raw_response"]
                lines += ["", "    " + json.dumps(raw.get("usage")), ""]
            elif event["event"] == "call_failed":
                lines += ["Request failed. See the local event log.", ""]
    (session.run_dir / "transcripts.md").write_text("\n".join(lines), encoding="utf-8")


def _results(session, trials, config):
    if config["id"] == HISTORY_ID:
        yield from history_games(session, config, trials, save_image)
        return
    for trial in trials:
        if isinstance(trial, WidthTrial):
            yield compare_width(session, trial, config)
        else:
            yield play(session, trial, config)


def run(root: Path, config: dict, data: dict, trials: list[Trial] | list[WidthTrial], session: RunSession) -> None:
    revision = git_provenance(root)
    if not session.dry_run:
        ceiling = {ORDERED_ID: ORDERED_BUDGET, FACTORIAL_ID: FACTORIAL_BUDGET}.get(config["id"], MAX_BUDGET)
        if session.run_budget_usd != ceiling or Decimal(config["budget_usd"]) != ceiling:
            raise ValueError(f"Live run requires the ${ceiling} session limit")
        if revision["dirty"] or not revision["revision"]:
            raise ValueError("Live run requires the reviewed code and cases committed in a clean checkout")
        if not session.budget_settings.ledger.is_file():
            raise ValueError("Connect this checkout to the existing campaign ledger before live use")
    session.run_dir.mkdir(parents=True, exist_ok=False)
    digest, paths = source_tree_fingerprint(root)
    write_json(session.run_dir / "manifest.json", {
        "experiment_id": session.experiment_id, "run_id": session.run_id,
        "dry_run": session.dry_run, "git": revision, "config": config,
        "cases": data, "trials": [asdict(t) for t in trials],
        "source_sha256": digest, "source_paths": paths,
        "workspace_sha256": file_sha256(root / "workspace.toml"),
        "versions": {key: installed_version(key) for key in ("openai", "pillow")},
        "run_limit_usd": session.run_budget_usd,
    })
    results = []
    completed = False
    try:
        with session.accounting():
            for result in _results(session, trials, config):
                append_jsonl(session.results_path, result)
                results.append(result)
                if result["outcome"] == "unverified":
                    raise ProviderError("Unverifiable token counts. Stop and inspect the raw response.")
        if config["id"] == "visual-suppression-v1":
            write_json(session.run_dir / "coverage.json", coverage(trials, results, config["minimum_joint"]))
        elif config["id"] == FACTORIAL_ID:
            write_json(session.run_dir / "factorial.json", analyze_factorial(trials, results))
        elif config["id"] == REPEAT_ID:
            write_json(session.run_dir / "repeats.json", summarize_repeats(trials, results))
        elif config["id"] == COLOR_COUNT_ID:
            write_json(session.run_dir / "disk-choices.json", disk_choices(trials, results))
        elif config["id"] == ORDERED_ID:
            write_json(session.run_dir / "ordered-gray.json", analyze_ordered(trials, results))
        completed = True
    finally:
        write_transcripts(session)
        write_json(session.run_dir / "status.json", {
            "trials_recorded": len(results), "trials_planned": len(trials),
            "settled_usd": session.run_spent_usd, "dry_run": session.dry_run,
            "completed": completed,
        })
        write_artifact_checksums(session.run_dir)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    task = parser.add_mutually_exclusive_group()
    task.add_argument("--move-history", action="store_true", help="compare current board with and without past moves")
    task.add_argument("--one-turn", action="store_true", help="ask for a whole game in one reply")
    task.add_argument("--ordered-gray", action="store_true", help="test grayscale, brightness order and repeatability")
    task.add_argument("--color-count", action="store_true", help="compare disk colors and disk counts")
    task.add_argument("--rank-repeat", action="store_true", help="repeat the width and rank controls")
    task.add_argument("--factorial", action="store_true", help="run the matched prompt comparison")
    task.add_argument("--suppression", action="store_true", help="calibrate three suppression prompts")
    task.add_argument("--ranks", action="store_true", help="compare plain and numbered images with exact text")
    task.add_argument("--width", action="store_true", help="compare disk widths without asking for moves")
    task.add_argument("--hanoi", action="store_true", help="select the original gameplay probe")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="exercise all trials with an offline oracle")
    mode.add_argument("--live", action="store_true", help="send the selected cases after run approval")
    parser.add_argument("--max-spend-usd", choices=["3.00", "3", "12", "12.00", "32", "32.00"])
    parser.add_argument("--confirm-live-spend", action="store_true")
    args = parser.parse_args(argv)
    ceiling = ORDERED_BUDGET if args.ordered_gray else FACTORIAL_BUDGET if args.factorial else MAX_BUDGET
    if args.live:
        if not (args.move_history or args.one_turn or args.ordered_gray or args.color_count
                or args.rank_repeat or args.factorial or args.suppression or args.ranks or args.width or args.hanoi):
            parser.error("Select the approved run with --move-history, --one-turn, --ordered-gray, --color-count, "
                         "--rank-repeat, --factorial, --suppression, --ranks, --width or --hanoi")
        if not args.confirm_live_spend or Decimal(args.max_spend_usd or "0") != ceiling:
            parser.error(f"Live mode requires --confirm-live-spend --max-spend-usd {ceiling}")
    elif args.confirm_live_spend or args.max_spend_usd is not None:
        parser.error("Spend flags require --live")
    workspace = load_workspace()
    if args.move_history:
        load, tasks = load_history_design, "4 boards, 2 models, 2 conditions, shared openings, up to 424 calls"
    elif args.one_turn:
        load, tasks = load_one_turn_design, "10 starts, image and text, 2 models, one reply each, no retries"
    elif args.ordered_gray:
        load, tasks = load_ordered_design, "20 boards, 8 palettes, 2 models, 16 rounds, no retries"
    elif args.color_count:
        load, tasks = load_color_count_design, "3 disk palettes, 4 to 7 disks, 2 models, no retries"
    elif args.rank_repeat:
        load, tasks = load_rank_repeat_design, "4 boards, 5 views, 2 models, 4 rounds, no retries"
    elif args.factorial:
        load, tasks = load_factorial_design, "48 boards, 6 core + 9 exploratory prompts, 2 models, no retries"
    elif args.suppression:
        load, tasks = load_suppression_design, "24 fresh boards, 3 prompts, 2 models, no retries"
    elif args.ranks:
        load, tasks = load_rank_design, "one first move each, no retries"
    elif args.width:
        load, tasks = load_width_design, "one width judgment each, no retries"
    else:
        load, tasks = load_design, "2 short games included"
    config, data, trials = load(workspace.root / "experiments/visual_hanoi")
    rate = trials[0].model.rate
    kind = ("confirmation" if args.ordered_gray else "factorial" if args.factorial
            else "calibration" if args.suppression else "development")
    print(f"{config['id']}: {len(trials)} {kind} trials, {tasks}")
    print(f"Live cap ${ceiling}. Maximum reservation per request "
          f"${rate.reserve_cost(rate.max_input_tokens, config['max_output_tokens'])}.")
    if not (args.dry_run or args.live):
        print("Plan only. No provider or ledger opened.")
        return 0
    session = RunSession(
        experiment_id="visual_hanoi", output_dir=workspace.root / "artifacts/runs/visual_hanoi",
        budget=workspace.budget, dry_run=not args.live, run_budget_usd=ceiling,
        provider_factory=provider, run_name=config["id"] if config["id"] != "visual-hanoi-dev-v1" else None,
    )
    print("Live" if args.live else "Offline oracle", session.run_dir, flush=True)
    try:
        run(workspace.root, config, data, trials, session)
    except (BudgetExceeded, BudgetUncertain, ProviderError, ValueError) as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 1
    print(f"Completed. Settled USD {session.run_spent_usd}. Review transcripts.md first.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
