"""Pointing probe: each Astra answers each image with and without the code tool.

With no flags this prints the plan. `--dry-run` exercises every trial offline with a
stand-in that reads the answer key, never the picture. Only `--live` with its spend
flags can spend. `--make-images` writes the development images and their answer key.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from eval_core.artifacts import (
    append_jsonl, file_sha256, installed_version, source_tree_fingerprint,
    write_artifact_checksums, write_json,
)
from eval_core.budget import BudgetExceeded, BudgetUncertain
from eval_core.models import GenerationRequest, GenerationResponse, ModelConfig, RateCard, TokenUsage
from eval_core.providers import Provider, ProviderError, ProviderRefusal, create_provider
from eval_core.runtime import RunSession
from eval_core.workspace import git_provenance, load_workspace

from .pointing import Scene, development_scenes, reference_crossing, render, score

EXPERIMENT = "tool_assisted_perception"
CONFIG = "configs/pointing-probe-v1.toml"
CONDITIONS = ("no_code", "code")

QUESTION = """\
The image shows a blue arrow and, on the right, a vertical ruler numbered from 0 at \
the top to 100 at the bottom.

Imagine the arrow's shaft extended in a straight line, in the direction the arrow \
points, until it reaches the ruler. At what number does that line cross the ruler?"""

# Added in the code condition only. The tool is offered, not required.
CODE_NOTE = """\
You have a python tool. The image is also in its sandbox, as a file under /mnt/data. \
You may use the tool in any way you like, or not at all."""

ANSWER_FORMAT = """\
Give your best estimate to one decimal place. End your reply with a line of the form
CROSSING: <number>"""


def prompt_for(condition: str) -> str:
    parts = [QUESTION, CODE_NOTE, ANSWER_FORMAT] if condition == "code" else [QUESTION, ANSWER_FORMAT]
    return "\n\n".join(parts)


@dataclass(frozen=True)
class Trial:
    id: str
    scene: Scene
    model: ModelConfig
    condition: str

    def request(self, config: dict, png: bytes) -> GenerationRequest:
        # The metadata stays local. The provider receives the prompt and the image.
        return GenerationRequest(
            stage=self.condition, prompt=prompt_for(self.condition),
            max_output_tokens=config["max_output_tokens"], image_png=png,
            code_tool=self.condition == "code", max_tool_calls=config["max_tool_calls"],
            # A reply that runs out of output tokens is scored as no answer.
            allow_unfinished=True,
            # Reasoning over an image can outlast the provider's default 90 seconds.
            timeout_seconds=config["timeout_seconds"],
            metadata={"scene": self.scene.id, "image": f"{self.scene.id}.png", "condition": self.condition},
        )


def models_from(config: dict) -> list[ModelConfig]:
    price = config["pricing"]
    rate = RateCard(
        input_usd_per_million=Decimal(price["input"]), output_usd_per_million=Decimal(price["output"]),
        max_input_tokens=price["max_input_tokens"], verified_at=price["verified_at"], source=price["source"],
        cached_input_usd_per_million=Decimal(price["cached"]),
        cache_write_usd_per_million=Decimal(price["cache_write"]),
        container_session_usd=Decimal(price["container_session"]),
    )
    return [ModelConfig(name, "openai", name, rate, reasoning_effort=config["effort"])
            for name in config["models"]]


def plan(scenes: list[Scene], models: list[ModelConfig]) -> list[Trial]:
    """All four cells for one image before the next image, starting one cell later each time.

    A run that stops early for its spending ceiling then loses whole images, not one
    model or one condition, and no cell always goes first.
    """
    cells = [(model, condition) for model in models for condition in CONDITIONS]
    trials = []
    for index, scene in enumerate(scenes):
        shift = index % len(cells)
        for model, condition in cells[shift:] + cells[:shift]:
            trials.append(Trial(f"{scene.id}-{model.id}-{condition}", scene, model, condition))
    return trials


def make_images(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    rows = []
    for scene in development_scenes():
        png = render(scene)
        (directory / f"{scene.id}.png").write_bytes(png)
        rows.append({
            "id": scene.id, "pair": scene.pair, "center_x": scene.center_x, "center_y": scene.center_y,
            "crossing": scene.crossing, "reference_crossing": round(reference_crossing(png), 3),
            "sha256": hashlib.sha256(png).hexdigest(),
        })
    write_json(directory / "manifest.json", {
        "id": directory.name, "generator": "tool_assisted_perception.pointing.development_scenes",
        "pillow": installed_version("pillow"), "scenes": rows,
    })


def load_design(home: Path) -> tuple[dict, dict, dict[str, bytes], list[Trial]]:
    with (home / CONFIG).open("rb") as handle:
        config = tomllib.load(handle)
    directory = home / "data" / config["images"]
    data = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    scenes, images = [], {}
    for row in data["scenes"]:
        png = (directory / f"{row['id']}.png").read_bytes()
        if hashlib.sha256(png).hexdigest() != row["sha256"]:
            raise ValueError(f"{row['id']}.png does not match its manifest")
        scenes.append(Scene(row["id"], row["pair"], row["center_x"], row["center_y"], row["crossing"]))
        images[row["id"]] = png
    return config, data, images, plan(scenes, models_from(config))


class AnswerKey(Provider):
    """Offline stand-in. Reads the answer key, never the picture. Costs are illustrative."""

    def __init__(self, config: ModelConfig, key: dict[str, float]) -> None:
        super().__init__(config)
        self.key = key

    def count_input_tokens(self, request: GenerationRequest) -> int:
        return 1400

    def generate(self, request: GenerationRequest) -> GenerationResponse:
        text = f"CROSSING: {self.key[request.metadata['scene']]:.1f}"
        usage = TokenUsage(self.count_input_tokens(request), 200)
        raw = {"stand_in": True, "output": [], "usage": {
            "input_tokens": usage.input_tokens, "output_tokens": usage.output_tokens,
            "output_tokens_details": {"reasoning_tokens": 0},
        }}
        return GenerationResponse(text, self.config.model, usage, None, "completed", "completed", raw)


def observe(reply: GenerationResponse) -> dict:
    """What the model did, read from the raw response. Tool use is an outcome of its own."""
    raw = reply.raw if isinstance(reply.raw, dict) else {}
    calls = [item for item in raw.get("output") or [] if item.get("type") == "code_interpreter_call"]
    shown = sum(1 for call in calls for output in call.get("outputs") or [] if output.get("type") == "image")
    details = (raw.get("usage") or {}).get("output_tokens_details") or {}
    return {
        "status": reply.status, "tool_calls": len(calls), "images_shown": shown,
        "input_tokens": reply.usage.total_input_tokens, "output_tokens": reply.usage.output_tokens,
        "reasoning_tokens": details.get("reasoning_tokens"),
    }


def summarize(trials: list[Trial], results: list[dict]) -> dict:
    """Per model and condition. A probe reports errors as they are, with no test."""
    cells = []
    for model in dict.fromkeys(trial.model.id for trial in trials):
        for condition in CONDITIONS:
            rows = [r for r in results if r["model"] == model and r["condition"] == condition]
            answered = [r for r in rows if r["outcome"] == "answered"]
            units = [abs(r["error_units"]) for r in answered]
            degrees = [abs(r["error_degrees"]) for r in answered]
            cells.append({
                "model": model, "condition": condition,
                "planned": sum(1 for t in trials if t.model.id == model and t.condition == condition),
                "run": len(rows), "answered": len(answered),
                "median_abs_error_units": round(statistics.median(units), 3) if units else None,
                "max_abs_error_units": round(max(units), 3) if units else None,
                "median_abs_error_degrees": round(statistics.median(degrees), 3) if degrees else None,
                "within_one_unit": sum(1 for u in units if u <= 1.0),
                "used_tool": sum(1 for r in rows if r.get("tool_calls")),
                "showed_itself_an_image": sum(1 for r in rows if r.get("images_shown")),
                "settled_usd": sum((Decimal(r["cost_usd"]) for r in rows if "cost_usd" in r), Decimal()),
            })
    return {"cells": cells, "trials": results}


def clip(text: str, limit: int = 3000) -> str:
    return text if len(text) <= limit else f"{text[:limit]}\n... [{len(text)} characters in all]"


def write_transcripts(session: RunSession) -> None:
    """Prompts, images, code, tool output and replies as sent and received, ungraded."""
    title = "Offline walkthrough with the answer key" if session.dry_run else "Pointing probe transcripts"
    lines = ["# " + title, "", session.run_id, "",
             "Nothing here is graded. Scores are in `summary.json`.", ""]
    if session.events_path.is_file():
        for row in session.events_path.read_text(encoding="utf-8").splitlines():
            event = json.loads(row)
            if event["event"] == "call_started":
                meta = event["request_metadata"]
                lines += [f"## {event['trial_id']}", "",
                          f"Model `{event['model']}`, condition `{meta['condition']}`.", "",
                          "**Prompt**", "", event["prompt"], "", f"![Image](images/{meta['image']})", ""]
            elif event["event"] == "call_received":
                raw = event["raw_response"] if isinstance(event["raw_response"], dict) else {}
                shown, replied = 0, False
                for item in raw.get("output") or []:
                    if item.get("type") == "code_interpreter_call":
                        lines += ["**Code run**", "", "```python", item.get("code") or "", "```", ""]
                        for output in item.get("outputs") or []:
                            url = str(output.get("url") or "")
                            if output.get("type") == "logs":
                                lines += ["Printed:", "", "```", clip(output.get("logs") or ""), "```", ""]
                            elif output.get("type") == "image" and url.startswith("data:image/") and ";base64," in url:
                                shown += 1
                                kind = url[len("data:image/"):url.index(";")]
                                name = f"shown/{event['trial_id']}-{shown}.{'png' if kind == 'png' else 'jpg'}"
                                path = session.run_dir / name
                                path.parent.mkdir(exist_ok=True)
                                path.write_bytes(base64.b64decode(url.split(";base64,", 1)[1]))
                                lines += ["The code showed the model this image:", "", f"![Shown]({name})", ""]
                            else:
                                lines += [f"Other output of type `{output.get('type')}`.", ""]
                    elif item.get("type") == "message":
                        for part in item.get("content") or []:
                            replied = True
                            text = part.get("text") or part.get("refusal") or ""
                            lines += ["**Reply**", ""] + ["    " + line for line in text.splitlines()] + [""]
                if not replied:
                    lines += ["**Reply**", ""] + ["    " + line for line in (event["text"] or "(none)").splitlines()] + [""]
                lines += [f"Status `{event['status']}`. Usage:", "", "    " + json.dumps(raw.get("usage")), ""]
            elif event["event"] == "call_failed":
                lines += ["Request failed. See the local event log.", ""]
    (session.run_dir / "transcripts.md").write_text("\n".join(lines), encoding="utf-8")


def run(root: Path, config: dict, data: dict, images: dict[str, bytes], trials: list[Trial],
        session: RunSession) -> str | None:
    """Returns why the run stopped early, or nothing if every trial ran."""
    revision = git_provenance(root)
    if not session.dry_run:
        if session.run_budget_usd != Decimal(config["budget_usd"]):
            raise ValueError(f"Live run requires the ${config['budget_usd']} run ceiling")
        if revision["dirty"] or not revision["revision"]:
            raise ValueError("Live run requires the reviewed code and images committed in a clean checkout")
        if not session.budget_settings.ledger.is_file():
            raise ValueError("Connect this checkout to the existing campaign ledger before live use")
    session.run_dir.mkdir(parents=True, exist_ok=False)
    (session.run_dir / "images").mkdir()
    for name, png in images.items():
        (session.run_dir / "images" / f"{name}.png").write_bytes(png)
    digest, paths = source_tree_fingerprint(root)
    write_json(session.run_dir / "manifest.json", {
        "experiment_id": session.experiment_id, "run_id": session.run_id, "dry_run": session.dry_run,
        "git": revision, "config": config, "images": data,
        "prompts": {condition: prompt_for(condition) for condition in CONDITIONS},
        "trials": [{"id": t.id, "scene": t.scene.id, "model": t.model.id, "condition": t.condition}
                   for t in trials],
        "source_sha256": digest, "source_paths": paths,
        "workspace_sha256": file_sha256(root / "workspace.toml"),
        "versions": {key: installed_version(key) for key in ("openai", "pillow")},
        "run_limit_usd": session.run_budget_usd,
    })
    results: list[dict] = []
    stopped = None
    completed = False
    try:
        with session.accounting():
            for trial in trials:
                result = {"trial_id": trial.id, "scene": trial.scene.id, "pair": trial.scene.pair,
                          "model": trial.model.id, "condition": trial.condition,
                          "truth": round(trial.scene.crossing, 3)}
                try:
                    reply, cost = session.call(
                        trial.model, trial.request(config, images[trial.scene.id]), trial_id=trial.id)
                except BudgetExceeded as exc:
                    # The run ceiling, the campaign ceiling, or a campaign another run blocked.
                    stopped = str(exc)
                    break
                except ProviderRefusal:
                    result["outcome"] = "refusal"
                else:
                    result.update(score(trial.scene, reply.text), cost_usd=str(cost), **observe(reply))
                append_jsonl(session.results_path, result)
                results.append(result)
                print(f"{trial.id}: {result['outcome']}", flush=True)
        completed = stopped is None
    finally:
        write_transcripts(session)
        write_json(session.run_dir / "summary.json", summarize(trials, results))
        write_json(session.run_dir / "status.json", {
            "trials_recorded": len(results), "trials_planned": len(trials),
            "settled_usd": session.run_spent_usd, "dry_run": session.dry_run,
            "completed": completed, "stopped": stopped,
        })
        write_artifact_checksums(session.run_dir)
    return stopped


def load_key(root: Path) -> None:
    """Read OPENAI_API_KEY from `.env` here or in the primary worktree. Never printed."""
    if os.environ.get("OPENAI_API_KEY"):
        return
    common = subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir"], text=True).strip()
    for path in (root / ".env", Path(common).parent / ".env"):
        if path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                name, _, value = line.strip().removeprefix("export ").partition("=")
                if name.strip() == "OPENAI_API_KEY" and value.strip():
                    os.environ["OPENAI_API_KEY"] = value.strip().strip("\"'")
                    return
    raise ValueError("OPENAI_API_KEY was not found")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--make-images", action="store_true", help="write the development images and answer key")
    mode.add_argument("--dry-run", action="store_true", help="exercise all trials offline with the answer key")
    mode.add_argument("--live", action="store_true", help="send the trials after run approval")
    parser.add_argument("--max-spend-usd")
    parser.add_argument("--confirm-live-spend", action="store_true")
    args = parser.parse_args(argv)
    workspace = load_workspace()
    home = workspace.root / "experiments" / EXPERIMENT
    if args.make_images:
        with (home / CONFIG).open("rb") as handle:
            directory = home / "data" / tomllib.load(handle)["images"]
        make_images(directory)
        print(f"Wrote {directory}")
        return 0
    config, data, images, trials = load_design(home)
    ceiling = Decimal(config["budget_usd"])
    if args.live:
        if not args.confirm_live_spend or Decimal(args.max_spend_usd or "0") != ceiling:
            parser.error(f"Live mode requires --confirm-live-spend --max-spend-usd {ceiling}")
    elif args.confirm_live_spend or args.max_spend_usd is not None:
        parser.error("Spend flags require --live")
    rate = trials[0].model.rate
    with_code = rate.reserve_cost(rate.max_input_tokens, config["max_output_tokens"]) + rate.container_session_usd
    print(f"{config['id']}: {len(trials)} trials, {len(images)} images, "
          f"{len(config['models'])} models, with and without code, effort {config['effort']}")
    print(f"Run ceiling ${ceiling}. A request with code reserves ${with_code}.")
    if not (args.dry_run or args.live):
        for trial in trials:
            print(" ", trial.id)
        print("Plan only. No provider or ledger opened.")
        return 0
    if args.live:
        load_key(workspace.root)
    key = {scene["id"]: scene["crossing"] for scene in data["scenes"]}
    session = RunSession(
        experiment_id=EXPERIMENT, output_dir=workspace.root / "artifacts/runs" / EXPERIMENT,
        budget=workspace.budget, dry_run=not args.live, run_budget_usd=ceiling, run_name=config["id"],
        provider_factory=lambda model, *, dry_run: (
            AnswerKey(model, key) if dry_run else create_provider(model, dry_run=False)),
    )
    print("Live" if args.live else "Offline answer key", session.run_dir, flush=True)
    try:
        stopped = run(workspace.root, config, data, images, trials, session)
    except (BudgetUncertain, ProviderError, ValueError) as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 1
    if stopped:
        print(f"Stopped early: {stopped}", file=sys.stderr)
    print(f"Settled USD {session.run_spent_usd}. Read transcripts.md before summary.json.")
    return 1 if stopped else 0


if __name__ == "__main__":
    sys.exit(main())
