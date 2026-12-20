"""Development checks on palette and disk count with the same first-move task."""

from collections import Counter, defaultdict
from pathlib import Path
from random import Random
import tomllib

from .board import legal_moves, optimal_moves
from .design import Trial, astra_models
from .factorial_analysis import _score
from .rank_repeat import load_rank_repeat_design

STUDY = "visual-color-count-dev-v1"
VIEWS = ("plain", "alternate", "grayscale")


def _count_cases(families: list[dict]):
    for family in families:
        tops = set()
        for role, field in enumerate(("move", "stay"), 1):
            actions = set()
            for n, state in zip(range(4, 8), family[field], strict=True):
                if len(state) != n or state[-1] == "C" or set(state) != set("ABC"):
                    raise ValueError("Expected an occupied, off-goal layout for each size")
                tops.add(tuple(state.index(p) for p in "ABC"))
                best, = optimal_moves(state)
                if state.index(best[5]) + 1 != role or len(legal_moves(state)) != 3:
                    raise ValueError("Unexpected optimal disk or legal choices")
                actions.add(best)
                yield f"{family['id']}{role}-{n}", state, family["palette"], "plain"
            if len(actions) != 1:
                raise ValueError("The optimal move changed across sizes")
        if len(tops) != 1:
            raise ValueError("Exposed disks changed within a family")


def load_color_count_design(home: Path) -> tuple[dict, dict, list[Trial]]:
    plan = tomllib.loads((home / "data/color-count.toml").read_text(encoding="utf-8"))
    families = plan.pop("families")
    if (plan["id"] != STUDY or plan["split"] != "development"
            or plan["rounds"] != 4 or [family["id"] for family in families] != ["X", "Y"]):
        raise ValueError("Unexpected color and count probe")
    earlier, data, _ = load_rank_repeat_design(home)
    config = {k: earlier[k] for k in ("models", "pricing", "effort", "budget_usd", "max_output_tokens",
                                       "retries", "bank_sha256", "prompt_id", "prompts")}
    config.update(plan, views=list(VIEWS))
    models = astra_models(config)
    colors = [(f"{letter}{i}", s, p["palette"], view)
              for letter, p in zip("AB", data["pairs"], strict=True)
              for i, s in enumerate(p["states"], 1) for view in VIEWS]
    counts = list(_count_cases(families))
    data["families"] = families
    rng = Random(config["order_seed"])
    trials = []
    for rnd in range(1, config["rounds"] + 1):
        order = [(panel, i, case) for panel, items in (("color", colors), ("count", counts))
                 for i, case in enumerate(items)]
        rng.shuffle(order)
        for panel, index, (name, state, palette, view) in order:
            for model in (models if (rnd + index) % 2 else models[::-1]):
                trials.append(Trial(model, f"{panel}-r{rnd}-{name}", "move", state, view,
                                    palette, config["prompt_id"]))
    if len(trials) != 224 or len({t.id for t in trials}) != len(trials):
        raise ValueError("Unexpected number of distinct requests")
    return config, data, trials


def disk_choices(trials: list[Trial], results: list[dict]) -> list[dict]:
    """Separate choice of disk 1 from the quality of the move and its token count."""
    if len(trials) != 224 or len({t.id for t in trials}) != 224:
        raise ValueError("Expected the complete color and count schedule")
    groups = defaultdict(Counter)
    for trial, result in zip(trials, results, strict=True):
        score = _score(trial, result)
        panel = trial.name.split("-", 1)[0]
        best, = optimal_moves(trial.state)
        key = panel, trial.model.model, len(trial.state), trial.view, best[5] == trial.state[0]
        row = groups[key]
        row["assigned"] += 1
        row.update(score)
        first = score["legal"] and result["attempts"][0]["answer"][5] == trial.state[0]
        row["disk_one"] += int(first)
        row["legal_zero"] += int(score["legal"] and score["zero"])
        row["disk_one_zero"] += int(first and score["zero"])
    return [dict(panel=p, model=m, disks=n, view=v, disk_one_optimal=optimal, **row)
            for (p, m, n, v, optimal), row in sorted(groups.items())]
