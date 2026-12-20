"""Four fresh first replies to every development board, representation and model."""

from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
from random import Random
import tomllib

from eval_core.artifacts import file_sha256
from .board import optimal_moves
from .design import MODEL_IDS, Trial, _paired_starts, astra_models, load_rank_design
from .factorial_analysis import _score

STUDY = "visual-rank-repeat-dev-v1"
VIEWS = ("plain", "wide", "numbered", "wide-numbered", "text")


def load_rank_repeat_design(home: Path) -> tuple[dict, dict, list[Trial]]:
    plan = tomllib.loads((home / "data/rank-repeat.toml").read_text(encoding="utf-8"))
    if (plan["id"] != STUDY or plan["split"] != "development" or plan["rounds"] != 4
            or plan["pair_ids"] != ["new-a", "new-b"] or tuple(plan["views"]) != VIEWS
            or plan["wide_step_px"] != 24 or plan["prompt_id"] != "fable_05"):
        raise ValueError("Unexpected development repeat plan")
    config, data, _ = load_rank_design(home)
    pairs = [p for p in data["pairs"] if p["id"] in plan["pair_ids"]]
    if [p["id"] for p in pairs] != plan["pair_ids"]:
        raise ValueError("Missing rank comparison pair")
    cases = dict(split=plan["split"], pairs=pairs)
    starts = list(_paired_starts(cases, {6}))
    for pair in pairs:
        # Both top configurations match. The correct source must switch
        # between the smallest disk and a larger disk within each pair.
        if {optimal_moves(s)[0][5] == s[0] for s in pair["states"]} != {False, True}:
            raise ValueError("Expected a switch in whether disk 1 should move")

    bank = home / "notes/prompt-candidates.toml"
    digest = tomllib.loads((home / "configs/factorial-v1.toml").read_text())["bank_sha256"]
    if file_sha256(bank) != digest:
        raise ValueError("Prompt bank differs from the reviewed comparison")
    arm = plan["prompt_id"]
    prompts = tomllib.loads(bank.read_text(encoding="utf-8"))["candidate"]
    system, = (p["system"] for p in prompts if p["id"] == arm)
    config.update(plan, bank_sha256=digest, prompts={arm: system})
    models = astra_models(config)
    schedule = Random(plan["order_seed"])
    cells = list(product(starts, VIEWS))
    trials = []
    for round_no in range(1, plan["rounds"] + 1):
        order = list(range(len(cells)))
        schedule.shuffle(order)
        for index in order:
            (name, state, palette), view = cells[index]
            # Alternate the first model for each board and view across rounds.
            for model in (models if (index + round_no) % 2 else models[::-1]):
                trials.append(Trial(model, f"round-{round_no}-{name}", "move",
                                    state, view, palette, arm))
    if len(trials) != 160 or len({t.id for t in trials}) != 160:
        raise ValueError("Expected 160 distinct first attempts")
    return config, cases, trials


def summarize_repeats(trials: list[Trial], results: list[dict]) -> list[dict]:
    """Use the previous comparison's eligibility rule. No majority vote or retries."""
    groups = defaultdict(list)
    for t, result in zip(trials, results, strict=True):
        score = _score(t, result)
        groups[t.state, t.view, t.model.model].append((result["attempts"][0], score))
    states = {t.state for t in trials}
    if (len(states) != 4 or set(groups) != set(product(states, VIEWS, MODEL_IDS))
            or len({t.id for t in trials}) != 160 or any(len(g) != 4 for g in groups.values())):
        raise ValueError("Need all four repeats for each of 40 inputs")
    rows = []
    for (state, view, model), group in sorted(groups.items()):
        moves = [a["answer"] for a, score in group if score["usable"]]
        rows.append(dict(
            state=state, view=view, model=model, assigned=len(group),
            **{k: sum(score[k] for _, score in group) for k in group[0][1]},
            usable_moves=dict(Counter(moves)),
            usable_pairs=len(moves) * (len(moves) - 1) // 2,
            different_moves=sum(a != b for a, b in combinations(moves, 2)),
        ))
    return rows
