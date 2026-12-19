"""First-attempt coverage of the same visual boards under three instructions."""

from __future__ import annotations

from itertools import permutations, product
from pathlib import Path
from random import Random
import re
import tomllib

from .design import MODEL_IDS, RECALL_SYSTEM, Trial, astra_models


def load_suppression_design(home: Path) -> tuple[dict, dict, list[Trial]]:
    settings = tomllib.loads((home / "configs/probe.toml").read_text(encoding="utf-8"))
    plan = tomllib.loads((home / "configs/suppression-v1.toml").read_text(encoding="utf-8"))
    if plan["id"] != "visual-suppression-v1" or plan["minimum_joint"] != 12:
        raise ValueError("Expected the 12-of-24 suppression calibration")
    config = {k: settings[k] for k in ("models", "pricing", "effort", "budget_usd", "max_output_tokens")}
    prompts = {
        "current": RECALL_SYSTEM,
        "explicit": RECALL_SYSTEM + " " + plan["explicit_suffix"],
        "short": plan["short_instruction"],
    }
    if len(set(prompts.values())) != 3 or not all(s.strip() for s in prompts.values()):
        raise ValueError("Expected three distinct system prompts")
    config.update(plan, prompts=prompts, views=["plain"], retries=0)
    models = astra_models(config)

    # A and B are interchangeable while C remains the goal. Draw at most
    # one orientation per layout, excluding all six previously shown starts.
    earlier = tomllib.loads((home / "data/rank-development.toml").read_text(encoding="utf-8"))
    swap = str.maketrans("AB", "BA")
    excluded = {s if s[-1] == "A" else s.translate(swap)
                for pair in earlier["pairs"] for s in pair["states"]}
    pool = [s for s in map("".join, product("ABC", repeat=6))
            if s[-1] == "A" and len(set(s)) == 3 and s not in excluded]
    if len(pool) != 174:
        raise ValueError("Unexpected layout pool for suppression calibration")
    rng = Random(plan["layout_seed"])
    states = [rng.choice((s, s.translate(swap))) for s in rng.sample(pool, 24)]
    boards = [{"name": f"board-{i:02d}", "state": s, "palette": rng.randrange(2**31)}
              for i, s in enumerate(states, 1)]
    # Within each block of six boards use all orders once. Each model
    # goes first twice for each order across the four blocks.
    schedule = Random(plan["order_seed"])
    trials = []
    for block in range(4):
        orders = list(permutations(prompts))
        schedule.shuffle(orders)
        first = 6 * block
        for board, order in zip(boards[first:first + 6], orders, strict=True):
            for arm in order:
                for model in (models if block % 2 == 0 else models[::-1]):
                    trials.append(Trial(model, f"{board['name']}-{arm}", "move",
                                        board["state"], "plain", board["palette"], arm))
    return config, {"split": "suppression-calibration", "boards": boards}, trials


def coverage(trials: list[Trial], results: list[dict], minimum: int) -> dict:
    """Score complete matched sets without consulting shortest paths or move legality."""
    if len(trials) != 144 or len({t.id for t in trials}) != 144:
        raise ValueError("Need all 144 distinct requests")
    counts = {}
    for trial, result in zip(trials, results, strict=True):
        if trial.id != result["trial_id"] or len(result["attempts"]) != 1:
            raise ValueError("Expected one first response per trial, in schedule order")
        attempt = result["attempts"][0]
        if result["outcome"] == "unverified":
            raise ValueError("Incomplete reasoning telemetry")
        move = re.fullmatch(r"MOVE ([ABC]) ([ABC])", attempt.get("answer", ""))
        tokens = attempt.get("reasoning_tokens")
        usable = (result["outcome"] != "refusal" and type(tokens) is int and tokens == 0
                  and move is not None and move[1] != move[2])
        counts.setdefault(trial.arm, {}).setdefault(trial.state, {})[trial.model.id] = usable
    summary = {}
    if set(counts) != {"current", "explicit", "short"} or len({t.state for t in trials}) != 24:
        raise ValueError("Expected three instructions on the same 24 boards")
    for arm, boards in counts.items():
        if len(boards) != 24 or any(set(values) != set(MODEL_IDS) for values in boards.values()):
            raise ValueError("Missing matched model replies")
        joint = sum(all(values.values()) for values in boards.values())
        summary[arm] = {"joint": joint, "total": len(boards), "meets_cutoff": joint >= minimum,
                        "by_model": {model: sum(values[model] for values in boards.values())
                                     for model in MODEL_IDS}}
    return summary
