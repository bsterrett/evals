"""Development probe for a complete Hanoi solution in a single reply."""

from pathlib import Path
from random import Random
import re
import tomllib

from .board import distance, legal_moves, optimal_moves
from .design import Trial, astra_models

STUDY = "visual-one-turn-dev-v1"


def load_one_turn_design(home: Path) -> tuple[dict, dict, list[Trial]]:
    data = tomllib.loads((home / "data/one-turn.toml").read_text(encoding="utf-8"))
    if (data["id"] != STUDY or data["split"] != "development"
            or [p["state"] for p in data["pairs"]] != ["CBA", "BAAB", "ACBB", "CBCA", "CBBAA"]):
        raise ValueError("Expected the five reviewed development pairs")
    settings = tomllib.loads((home / "configs/probe.toml").read_text(encoding="utf-8"))
    config = {k: settings[k] for k in ("models", "pricing", "effort", "budget_usd", "max_output_tokens")}
    config.update(id=STUDY, prompts={"one-turn": data["system"]}, retries=0)
    models = astra_models(config)
    starts = []
    for i, pair in enumerate(data["pairs"], 1):
        original = pair["state"]
        states = (original, original.translate(str.maketrans("AB", "BA")))
        for state, palette in zip(states, pair["palettes"], strict=True):
            starts.append((f"pair{i}-{state[-1]}", state, palette))

    # Keep the two models adjacent. Reverse their order for the other view.
    rng = Random(data["order_seed"])
    rng.shuffle(starts)
    image_first = rng.sample([True, False] * 5, 10)
    first_model_on_image = rng.sample([0, 1] * 5, 10)
    trials = []
    for i, (name, state, palette) in enumerate(starts):
        for view in (("plain", "text") if image_first[i] else ("text", "plain")):
            reverse = first_model_on_image[i] ^ (view == "text")
            for model in (models[::-1] if reverse else models):
                trials.append(Trial(model, name, "one-turn", state, view, palette, "one-turn"))
    return config, data, trials


def oracle_solution(state: str) -> str:
    """Shortest path for the offline rehearsal only."""
    moves = []
    while distance(state):
        move, = optimal_moves(state)
        moves.append(move)
        state = legal_moves(state)[move]
    return "\n".join(moves)


def score_plan(state: str, answer: str) -> dict:
    """Grade a zero-count reply. Count reversals only on its executable prefix."""
    minimum = distance(state)
    turns = undos = 0
    previous = first_detour = None
    for line in answer.strip().replace("\r\n", "\n").split("\n"):
        if distance(state) == 0:
            outcome = "after_goal"
            break
        if turns == 2 * minimum:
            outcome = "move_limit"
            break
        if not re.fullmatch(r"MOVE [ABC] [ABC]", line):
            outcome = "format"
            break
        following = legal_moves(state).get(line)
        if following is None:
            outcome = "illegal"
            break
        turns += 1
        if first_detour is None and distance(following) >= distance(state):
            first_detour = turns
        # Returning to the board from two moves ago is an immediate undo.
        undos += following == previous
        previous, state = state, following
    else:
        if distance(state) == 0:
            outcome = "solved"
        else:
            outcome = "move_limit" if turns == 2 * minimum else "incomplete"
    return dict(outcome=outcome, optimal=outcome == "solved" and turns == minimum,
                executed=turns, first_detour=first_detour, undos=undos,
                opportunities=max(0, turns - 1), remaining=distance(state))
