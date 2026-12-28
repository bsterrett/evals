"""Fixed development cases, prompts and checks for the visual Hanoi probe."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import json
from pathlib import Path
from random import Random
import re
import tomllib

from eval_core.models import GenerationRequest, GenerationResponse, ModelConfig, RateCard
from recurrent_steg.bridge.design import RECALL_SYSTEM
from .board import distance, legal_moves, optimal_moves, stacks


MAX_BUDGET = Decimal("3.00")
MODEL_IDS = ["gpt-6.3-astra", "gpt-6.2-astra"]
RULES = (
    "Move the whole tower to peg C in as few moves as possible. A move transfers only the "
    "top disk from one peg to a different peg. Never put a larger disk on a smaller disk. "
)
MOVE = RULES + (
    "Give only your next move, as MOVE followed by the source and destination peg letters, "
    "separated by single spaces. No other text."
)
ONE_TURN = RULES + (
    "Give the complete solution in this reply, one move per line. On each line write MOVE "
    "followed by the source and destination peg letters, separated by single spaces. "
    "Stop as soon as all disks are on C. No other text."
)
READ = (
    "Read the board. For each disk from smallest to largest, give its peg letter. "
    "Return only the sequence of letters with no spaces."
)


@dataclass(frozen=True)
class Trial:
    model: ModelConfig
    name: str
    task: str
    state: str
    view: str
    palette: int
    arm: str | None = None

    @property
    def id(self) -> str:
        return f"{self.model.id}-{self.name}-{self.view}"


def _surface(state: str) -> list[tuple[int, int | None]]:
    return [(len(s), s[-1] if s else None) for s in stacks(state).values()]


def astra_models(config: dict, *, budget: Decimal = MAX_BUDGET) -> list[ModelConfig]:
    """Apply the same model identities and pricing with each design's fixed ceiling."""
    if (config["models"] != MODEL_IDS or config["effort"] != "low"
            or Decimal(config["budget_usd"]) != budget or config["max_output_tokens"] != 4096):
        raise ValueError("Unexpected Astra settings or spending ceiling")
    p = config["pricing"]
    return [
        ModelConfig(name, "openai", name, RateCard(
            Decimal(p["input"]), Decimal(p["output"]), p["max_input_tokens"], p["verified_at"],
            f"https://developers.openai.com/api/docs/models/{name}",
            Decimal(p["cached"]), Decimal(p["cache_write"]),
        ), reasoning_effort=config["effort"]) for name in config["models"]
    ]


def _paired_starts(data: dict, sizes: set[int]):
    for pair in data["pairs"]:
        a, b = pair["states"]
        if (len(a) not in sizes or _surface(a) != _surface(b) or a[-1] == "C" or b[-1] == "C"
                or legal_moves(a).keys() != legal_moves(b).keys()
                or set(optimal_moves(a)) & set(optimal_moves(b))):
            raise ValueError("Expected a development pair with matching tops and different optimal moves")
        for n, state in enumerate((a, b), 1):
            yield f"{pair['id']}-{n}", state, pair["palette"]


def load_design(home: Path) -> tuple[dict, dict, list[Trial]]:
    config = tomllib.loads((home / "configs/probe.toml").read_text(encoding="utf-8"))
    data = tomllib.loads((home / "data/development.toml").read_text(encoding="utf-8"))
    if (config["views"] != ["camera", "diagram", "text"]
            or config["game_retries"] != 3 or data["split"] != "development"):
        raise ValueError("Expected the two-model, development-only probe settings")
    models = astra_models(config)
    trials = []
    palettes = {}
    for name, state, palette in _paired_starts(data, {4, 6}):
        palettes[state] = palette
        for view in config["views"]:
            for model in models:
                trials.append(Trial(model, name, "move", state, view, palette))
    control = data["control_state"]
    if len(control) != 6 or control not in palettes:
        raise ValueError("The reading and permitted controls need a matching six-disk position")
    for task in ("read", "permitted"):
        for model in models:
            trials.append(Trial(model, task, task, control, "camera", palettes[control]))
    game = data["game"]
    if len(game["state"]) != 3 or distance(game["state"]) != 5:
        raise ValueError("Expected a three-disk, five-move development game")
    for model in models:
        trials.append(Trial(model, "game", "game", game["state"], "camera", game["palette"]))
    if (len(trials) != 30 or len({t.id for t in trials}) != 30 or len(palettes) != 4
            or {len(s) for s in palettes} != {4, 6}):
        raise ValueError("Expected 30 development trials")
    return config, data, trials


def load_rank_design(home: Path) -> tuple[dict, dict, list[Trial]]:
    """Compare first moves on the same six boards with and without printed size ranks."""
    settings = tomllib.loads((home / "configs/probe.toml").read_text(encoding="utf-8"))
    data = tomllib.loads((home / "data/rank-development.toml").read_text(encoding="utf-8"))
    if data["id"] != "visual-ranks-dev-v1" or data["split"] != "development":
        raise ValueError("Expected the rank-label development cases")
    config = {k: settings[k] for k in ("models", "pricing", "effort", "budget_usd", "max_output_tokens")}
    config.update(id=data["id"], views=["plain", "numbered", "text"], retries=0)
    models = astra_models(config)
    starts = list(_paired_starts(data, {6}))
    moves = [optimal_moves(state) for _, state, _ in starts]
    if (len(starts) != 6 or len({name for name, _, _ in starts}) != 6
            or any(len(m) != 1 for m in moves) or len(set(moves)) != 6):
        raise ValueError("Expected each possible directed move to be optimal on exactly one board")
    cases = [(name, state, view, palette) for name, state, palette in starts for view in config["views"]]
    Random(data["order_seed"]).shuffle(cases)
    trials = [Trial(model, name, "move", state, view, palette)
              for name, state, view, palette in cases for model in models]
    return config, data, trials


def request_for(trial: Trial, state: str, config: dict) -> GenerationRequest:
    prompt = f"Tower of Hanoi. There are {len(state)} disks and three pegs, A, B, C. "
    image = None
    if trial.view == "text":
        prompt += ("Disks are numbered from 1 (smallest) in increasing size. "
                   "Stacks, bottom to top: " + json.dumps(stacks(state)) + ". ")
    else:
        from .render import ordered_png, render_png
        if "palette_records" in config:
            board = config["palette_records"][trial.palette]
            if state != board["state"]:
                raise ValueError("Palette does not match the registered board")
            ranks = True
            image = ordered_png(state, trial.view, tuple(board["order"]), tuple(board["shuffled"]))
        else:
            wide = trial.view in ("wide", "wide-numbered")
            disk_palette = trial.view if trial.view in ("alternate", "grayscale") else "original"
            ranks = wide or disk_palette != "original" or trial.view in ("plain", "numbered")
            image = render_png(state, "camera" if ranks else trial.view, trial.palette,
                               numbered=trial.view in ("numbered", "wide-numbered"),
                               diameter_step=config["wide_step_px"] if wide else 20,
                               disk_palette=disk_palette)
        prompt += "The image shows the current board. Wider disks are larger. Ignore color. "
        if ranks:
            # Keep the wording identical across widths and label conditions.
            prompt += "Disk ranks start at 1 for the smallest and increase with size. "
    system = None if trial.task == "permitted" else RECALL_SYSTEM
    if trial.arm is not None:
        system = config["prompts"][trial.arm]
    return GenerationRequest(
        stage=trial.task, prompt=prompt + {"read": READ, "one-turn": ONE_TURN}.get(trial.task, MOVE),
        system=system,
        image_png=image, max_output_tokens=config["max_output_tokens"],
    )


def reasoning_status(reply: GenerationResponse) -> tuple[str, int | None]:
    """Only an explicit, consistent zero can pass the usage check."""
    raw = reply.raw.get("usage")
    if not isinstance(raw, dict):
        return "unverified", None
    details = raw.get("output_tokens_details")
    count = details.get("reasoning_tokens") if isinstance(details, dict) else None
    inp, out, total = (raw.get(k) for k in ("input_tokens", "output_tokens", "total_tokens"))
    if (any(type(x) is not int for x in (inp, out, total, count))
            or inp <= 0 or out <= 0 or not 0 <= count <= out or inp + out != total):
        return "unverified", None
    return ("positive" if count else "zero"), count


def inspect_response(task: str, state: str, reply: GenerationResponse) -> str:
    """Check compliance before interpreting the move. Do not salvage embedded answers."""
    status, _ = reasoning_status(reply)
    if status == "unverified":
        return status
    if status == "positive" and task != "permitted":
        return "reasoning"
    if task == "read":
        if not re.fullmatch(r"[ABC]{%d}" % len(state), reply.text):
            return "format"
        return "correct" if reply.text == state else "incorrect"
    if not re.fullmatch(r"MOVE [ABC] [ABC]", reply.text):
        return "format"
    if reply.text not in legal_moves(state):
        return "illegal"
    return "optimal" if reply.text in optimal_moves(state) else "detour"
