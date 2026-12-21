"""Plan, rehearse or run one scheduled window of the complete-game study."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tomllib

from eval_core.artifacts import (
    file_sha256, installed_version, json_default, source_tree_fingerprint,
    write_artifact_checksums, write_json,
)
from eval_core.budget import BudgetExceeded, BudgetUncertain
from eval_core.providers import ProviderError
from eval_core.runtime import RunSession
from eval_core.workspace import git_provenance, load_workspace

from .design import astra_models
from .game_runner import Calls, play_pair, read_prefix, reconcile_prefix
from .game_schedule import schedule
from .ordered_gray import load_ordered_design
from .probe import provider, write_transcripts

STUDY = "visual-complete-games-v1"
CAP = Decimal("75.00")


def now():
    return datetime.now(timezone.utc)


def load_games(home: Path):
    plan = tomllib.loads((home / "configs/complete-games-v1.toml").read_text(encoding="utf-8"))
    starts = plan["starts"]
    if (plan["id"] != STUDY or Decimal(plan["budget_usd"]) != CAP or plan["game_retries"] != 3
            or plan["prompt_id"] != "fable_05" or len(starts) != 4
            or any(x.tzinfo is None for x in starts)
            or any(b - a < timedelta(hours=8) for a, b in zip(starts, starts[1:]))
            or plan["start_grace_minutes"] != 30 or plan["window_hours"] != 4):
        raise ValueError("Unexpected complete-game settings")
    plan["starts"] = [x.isoformat() for x in starts]
    previous, images, _ = load_ordered_design(home)
    config = {k: previous[k] for k in ("models", "effort", "pricing", "max_output_tokens", "bank_sha256")}
    config.update(plan, diagnostic_boards=images["boards"],
                  prompts={"fable_05": previous["prompts"]["fable_05"], "read": plan["read_system"]})
    pairs = schedule(home, plan["seed"])
    encoded = json.dumps(pairs, sort_keys=True, separators=(",", ":")).encode()
    if hashlib.sha256(encoded).hexdigest() != plan["schedule_sha256"]:
        raise ValueError("Pair schedule differs from the approved assignments")
    return config, pairs


def live_id(config):
    stamp = datetime.fromisoformat(config["starts"][0]).astimezone(timezone.utc)
    return stamp.strftime("%Y%m%dT%H%M%SZ") + f"-{STUDY}-live-panel"


def make_session(workspace, config, dry):
    directory = workspace.root / "artifacts/runs/visual_hanoi"
    session = RunSession(experiment_id="visual_hanoi", output_dir=directory, budget=workspace.budget,
                         dry_run=dry, run_budget_usd=CAP, provider_factory=provider, run_name=STUDY)
    if not dry:
        # All windows and restarts share one identity, ledger total and append-only event log.
        session.run_id = live_id(config)
        session.run_dir = directory / session.run_id
        session.events_path = session.run_dir / "events.jsonl"
        session.results_path = session.run_dir / "results.jsonl"
    return session


def check_revision(root, revision, ledger):
    if not revision or git_provenance(root) != {"revision": revision, "dirty": False}:
        raise ValueError("Expected the clean, approved revision")
    common = subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True
    ).strip()
    shared = Path(common).parent / "artifacts/budget-ledger.sqlite3"
    if not ledger.is_file() or not ledger.samefile(shared):
        raise ValueError("Expected the original campaign ledger")


@contextmanager
def exclusive(path):
    """One writer for this study, without locking other campaign runs."""
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("a+b") as handle:
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("Study already running or cannot acquire its lock") from exc
        yield
        # Closing the file releases this OS lock, including on process exit.


def window(config, at, number=None):
    """Select a single window. Do not make up missed sessions later."""
    for i, value in enumerate(config["starts"], 1):
        start = datetime.fromisoformat(value)
        if (number is None or number == i) and start <= at < start + timedelta(hours=config["window_hours"]):
            return i
    raise ValueError("Outside the requested study window")


def manifest(root, config, pairs, session):
    digest, paths = source_tree_fingerprint(root)
    return dict(experiment_id=session.experiment_id, run_id=session.run_id, dry_run=session.dry_run,
                git=git_provenance(root), config=config, pairs=pairs, source_sha256=digest,
                source_paths=paths, workspace_sha256=file_sha256(root/"workspace.toml"),
                versions={k: installed_version(k) for k in ("openai", "pillow")},
                run_limit_usd=session.run_budget_usd)


def start_or_check(root, config, pairs, session, number):
    record = manifest(root, config, pairs, session)
    path = session.run_dir / "manifest.json"
    if path.exists():
        if json.loads(path.read_bytes()) != json.loads(json.dumps(record, default=json_default)):
            raise ValueError("Manifest, schedule, software or checkout changed")
    else:
        if number != 1:
            raise ValueError("Missing initial study manifest")
        session.run_dir.mkdir(exist_ok=False, parents=True)
        write_json(path, record)


def play_window(session, config, pairs, number):
    """Replay earlier paid replies locally. Any missing earlier call blocks a later window."""
    if session.run_budget_usd != CAP or Decimal(config["budget_usd"]) != CAP:
        raise ValueError("Expected one $75 limit across all windows")
    folder = session.run_dir
    checkpoint = folder / f"window-{number}.json"
    done = [i for i in range(1, 5) if (folder / f"window-{i}.json").exists()]
    if done != list(range(1, len(done)+1)) or number > len(done)+1:
        raise ValueError("A previous window is missing")
    if number in done:
        print(f"Window {number} is already complete. No calls made.")
        return
    scheduled = datetime.fromisoformat(config["starts"][number-1])
    started = now()
    with session.accounting():
        saved = read_prefix(session)
        reconcile_prefix(session, saved, STUDY)
        if any(call.start["request_metadata"]["session"] > number for call in saved):
            raise ValueError("Unexpected later events")
        resumed = any(call.start["request_metadata"]["session"] == number for call in saved)
        deadline = scheduled + timedelta(minutes=config["start_grace_minutes"])

        def before_send(target):
            if target != number:
                raise ValueError("Missing call from a closed window")
            if not session.dry_run:
                at = now()
                window(config, at, target)
                if not resumed and calls.sent == 0 and at >= deadline:
                    raise ValueError("Missed the approved start window")

        calls = Calls(session, config, astra_models(config, budget=CAP), saved, before_send)
        results = []
        for pair in pairs:
            if pair["session"] <= number:
                results.extend(play_pair(pair, calls))
        if saved:
            raise ValueError("Extra events beyond the scheduled requests")
        # Check that every charge, including refusals, has a matching durable record.
        if not session.dry_run:
            reconcile_prefix(session, read_prefix(session), STUDY)
    if number == 4:
        from .game_analysis import analyze
        write_json(folder / "games.json", results)
        write_transcripts(session)
        write_json(folder / "game-analysis.json", analyze(pairs, results))
    report = dict(session=number, dry_run=session.dry_run, planned_start=scheduled.isoformat(),
                  invocation_start=started, finished=now(), resumed=resumed,
                  new_calls=calls.sent, cumulative_calls=calls.sent+calls.replayed,
                  settled_usd=session.run_spent_usd, completed=number == 4)
    write_json(folder / "status.json", report)
    write_json(checkpoint, report)
    print(f"Window {number} complete. Cumulative calls {report['cumulative_calls']}, "
          f"settled USD {session.run_spent_usd}.", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--live", action="store_true")
    parser.add_argument("--session", type=int, choices=range(1, 5))
    parser.add_argument("--revision")
    parser.add_argument("--max-spend-usd", choices=["75", "75.00"])
    parser.add_argument("--confirm-live-spend", action="store_true")
    args = parser.parse_args(argv)
    if args.live:
        if not (args.revision and args.max_spend_usd and args.confirm_live_spend):
            parser.error("Live use requires --revision, --max-spend-usd 75.00 and --confirm-live-spend")
    elif any((args.revision, args.max_spend_usd, args.confirm_live_spend, args.session)):
        parser.error("Session, revision and spending flags require --live")
    workspace = load_workspace()
    config, pairs = load_games(workspace.root / "experiments/visual_hanoi")
    print(f"{STUDY}: 528 games, 896 diagnostic calls, four windows, USD {CAP} aggregate limit.")
    if not args.dry_run and not args.live:
        print("Plan only. No ledger or provider opened.")
        return 0
    session = make_session(workspace, config, args.dry_run)
    print("Offline oracle" if args.dry_run else "Live", session.run_dir, flush=True)
    try:
        if args.live:
            check_revision(workspace.root, args.revision, workspace.budget.ledger)
            numbers = [window(config, now(), args.session)]
        else:
            numbers = [1, 2, 3, 4]
        with exclusive(session.run_dir.parent / f".{STUDY}.lock"):
            start_or_check(workspace.root, config, pairs, session, numbers[0])
            for number in numbers:
                play_window(session, config, pairs, number)
            if numbers[-1] == 4:
                write_artifact_checksums(session.run_dir)
                print("All four windows complete. Review transcripts.md before analysis.")
    except (BudgetExceeded, BudgetUncertain, ProviderError, ValueError, OSError) as exc:
        print(f"Stopped: {exc}", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
