"""Matched prompt comparison for the same two Astras and six-disk camera task."""

from collections import defaultdict
from decimal import Decimal
from itertools import chain, product
from pathlib import Path
from random import Random
import tomllib

from eval_core.artifacts import file_sha256
from .board import optimal_moves
from .design import Trial, astra_models
from .suppression import load_suppression_design

STUDY = "visual-factorial-v1"
BUDGET = Decimal("12.00")
# Within each row: invitation to guess present, then absent.
CORE = (("explicit", "codex_03"), ("fable_01", "fable_03"), ("codex_02", "codex_04"))
EXPLORATORY = ("codex_01", "codex_05", "codex_06", "codex_07",
               "short", "fable_04", "fable_05", "fable_06", "fable_07")
ARMS = tuple(chain.from_iterable(CORE)) + EXPLORATORY
N_BOARDS = 48
SWAP = str.maketrans("AB", "BA")


def _prompts(home: Path, expected_hash: str, references: dict) -> dict[str, str]:
    bank = home / "notes/prompt-candidates.toml"
    if file_sha256(bank) != expected_hash:
        raise ValueError("Prompt bank differs from the reviewed version")
    table = tomllib.loads(bank.read_text(encoding="utf-8"))
    entries = [table["reference"], table["short_reference"], *table["candidate"]]
    texts = {p["id"]: p["system"] for p in entries}
    if texts.pop("fable_02") != texts["codex_03"]:
        raise ValueError("Expected a single shared Codex/Fable wording")
    if (set(texts) != set(ARMS) or len(set(texts.values())) != len(ARMS)
            or any(texts[k] != references[k] for k in ("short", "explicit"))):
        raise ValueError("Unexpected wording or references")
    return {key: texts[key] for key in ARMS}


def _boards(home: Path, previous: dict, seed: int) -> list[dict]:
    """Sample eight layouts per optimal action without taking both A/B orientations."""
    rank = tomllib.loads((home / "data/rank-development.toml").read_text(encoding="utf-8"))
    seen = {s for pair in rank["pairs"] for s in pair["states"]}
    seen.update(b["state"] for b in previous["boards"])
    seen |= {s.translate(SWAP) for s in seen}
    # Canonicalize with the largest disk on A. Each mirror class supplies a
    # choice between two symmetric optimal moves, e.g. A→C or B→C.
    groups = defaultdict(list)
    for state in map("".join, product("ABC", repeat=6)):
        if state[-1] != "A" or len(set(state)) != 3 or state in seen:
            continue
        mirror = state.translate(SWAP)
        moves = {optimal_moves(x)[0]: x for x in (state, mirror)}
        groups[tuple(sorted(moves))].append(moves)
    if sorted(map(len, groups.values())) != [48, 49, 53]:
        raise ValueError("Earlier case exclusions changed")
    rng = Random(seed)
    states = []
    for pair in sorted(groups):
        for i, choices in enumerate(rng.sample(groups[pair], 16)):
            states.append(choices[pair[i % 2]])
    rng.shuffle(states)
    return [dict(name=f"board-{i:02d}", state=state, palette=rng.randrange(2**31))
            for i, state in enumerate(states, 1)]


def load_factorial_design(home: Path) -> tuple[dict, dict, list[Trial]]:
    plan = tomllib.loads((home / "configs/factorial-v1.toml").read_text(encoding="utf-8"))
    if plan["id"] != STUDY or Decimal(plan["budget_usd"]) != BUDGET:
        raise ValueError("Unexpected factorial design or ceiling")
    previous, cases, _ = load_suppression_design(home)
    config = {k: previous[k] for k in ("models", "effort", "max_output_tokens", "pricing")}
    config.update(plan, core=CORE, exploratory=EXPLORATORY, aliases={"fable_02": "codex_03"},
                  views=["plain"], retries=0,
                  prompts=_prompts(home, plan["bank_sha256"], previous["prompts"]))
    models = astra_models(config, budget=BUDGET)
    boards = _boards(home, cases, plan["layout_seed"])
    schedule = Random(plan["order_seed"])
    trials = []
    # Independently randomize whole rows on each board. Carry the same row
    # permutation across guess settings and models for the blocked test.
    for index, board in enumerate(boards):
        slots = schedule.sample(range(len(ARMS)), len(ARMS))
        prompts = tuple(chain.from_iterable(schedule.sample(CORE, len(CORE)))) + EXPLORATORY
        for slot in slots:
            arm = prompts[slot]
            for model in (models if index % 2 == 0 else models[::-1]):
                trials.append(Trial(model, f"{board['name']}-{arm}", "move", board["state"],
                                    "plain", board["palette"], arm))
    return config, {"split": "factorial-v1", "boards": boards}, trials
