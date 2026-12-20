"""Frozen cases and matched colors for the first-move brightness comparison."""

from decimal import Decimal
from pathlib import Path
from random import Random
import tomllib

from eval_core.artifacts import file_sha256
from .board import legal_moves, optimal_moves
from .design import Trial, astra_models

STUDY = "visual-ordered-gray-v1"
SPLIT = "ordered-gray-v1"
BUDGET = Decimal("32.00")
ROUNDS = 16
SIZES = range(3, 8)
VIEWS = ("gray-original", "gray-shuffled", "gray-lighter", "gray-darker",
         "color-original", "color-reversed", "gray-reversed", "color-alternate")
STANDARD = ("color-original", "gray-original", "color-reversed", "gray-reversed", "color-alternate")
N_TRIALS = 20 * len(VIEWS) * ROUNDS * 2


def _verified_toml(path: Path, expected: str) -> dict:
    if file_sha256(path) != expected:
        raise ValueError(f"{path.name} differs from the reviewed inputs")
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _validate_cases(data: dict) -> None:
    boards = data["boards"]
    names = [f"{n}{letter}" for n in SIZES for letter in "ABCD"]
    if data["split"] != SPLIT or [b["name"] for b in boards] != names:
        raise ValueError("Expected four boards per size in the registered order")
    seen = set()
    for b in boards:
        state, order, shuffled = b["state"], b["order"], b["shuffled"]
        n = int(b["name"][0])
        mirror = state.translate(str.maketrans("AB", "BA"))
        if (len(state) != n or state[-1] == "C" or len(legal_moves(state)) != 3
                or state in seen or mirror in seen):
            raise ValueError("Invalid or repeated layout")
        seen.add(state)
        best, = optimal_moves(state)
        if state.index(best[5]) + 1 != (1 if b["name"][1] in "AB" else 2):
            raise ValueError("Unexpected optimal disk")
        if len(order) != n or len(set(order)) != n or not set(order) <= set(range(7)):
            raise ValueError("Expected distinct palette indices for each disk")
        ramp = [round(48 + 160*i/(n-1)) for i in range(n)]
        if sorted(shuffled) != ramp or shuffled in (ramp, ramp[::-1]):
            raise ValueError("Expected the same shades in nonmonotone order")


def load_ordered_design(home: Path) -> tuple[dict, dict, list[Trial]]:
    plan = tomllib.loads((home / "configs/ordered-gray-v1.toml").read_text(encoding="utf-8"))
    if plan["id"] != STUDY or plan["rounds"] != ROUNDS or plan["prompt_id"] != "fable_05":
        raise ValueError("Unexpected ordered grayscale plan")
    data = _verified_toml(home / "data/ordered-gray-v1.toml", plan["cases_sha256"])
    _validate_cases(data)
    bank = _verified_toml(home / "notes/prompt-candidates.toml", plan["bank_sha256"])
    arm = plan["prompt_id"]
    system, = (p["system"] for p in bank["candidate"] if p["id"] == arm)
    settings = tomllib.loads((home / "configs/probe.toml").read_text(encoding="utf-8"))
    config = {k: settings[k] for k in ("models", "effort", "max_output_tokens", "pricing")}
    config.update(plan, views=list(VIEWS), retries=0, prompts={arm: system})
    # Trial.palette indexes the fixed board's palette record for this study.
    config["palette_records"] = data["boards"]
    models = astra_models(config, budget=BUDGET)
    cells = [(i, view) for i in range(len(data["boards"])) for view in VIEWS]
    rng = Random(plan["order_seed"])
    trials = []
    for rnd in range(1, ROUNDS + 1):
        # A new permutation of all inputs every round. Pair the two models
        # and alternate which goes first on each image across rounds.
        for slot in rng.sample(range(len(cells)), len(cells)):
            i, view = cells[slot]
            board = data["boards"][i]
            name = f"r{rnd:02d}-{board['name']}"
            for model in (models if (slot + rnd) % 2 else models[::-1]):
                trials.append(Trial(model, name, "move", board["state"], view, i, arm))
    if len(trials) != N_TRIALS or len({t.id for t in trials}) != N_TRIALS:
        raise ValueError("Expected 5,120 distinct requests")
    return config, data, trials
