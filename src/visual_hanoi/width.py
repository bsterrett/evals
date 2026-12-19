"""Development-only, two-choice visual discrimination without a puzzle goal."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from random import Random
import tomllib

from eval_core.models import GenerationRequest, GenerationResponse, ModelConfig
from .board import stacks
from .design import RECALL_SYSTEM, astra_models, reasoning_status


@dataclass(frozen=True)
class WidthTrial:
    model: ModelConfig
    name: str
    view: str
    pegs: str
    diameters: tuple[int, int]
    colors: tuple[str, str] | None = None
    state: str | None = None
    palette: int | None = None

    @property
    def id(self) -> str:
        return f"{self.model.id}-width-{self.name}-{self.view}"

    @property
    def wider(self) -> str:
        return self.pegs[0] if self.diameters[0] > self.diameters[1] else self.pegs[1]

    def request(self, config: dict) -> GenerationRequest:
        from .render import render_pair, render_png

        left, right = self.pegs
        if self.state is None:
            image = render_pair(self.view, self.pegs, self.diameters, self.colors)
            targets = f"the disk on peg {left} and the disk on peg {right}"
        else:
            image = render_png(self.state, self.view, self.palette)
            targets = "the middle disk on peg B and the bottom disk on peg C"
        prompt = (f"Compare {targets}. Which disk is wider from left to right? "
                  f"Reply with only its peg letter, {left} or {right}.")
        return GenerationRequest("width", prompt, config["max_output_tokens"],
                                 system=RECALL_SYSTEM, image_png=image)

    def inspect(self, reply: GenerationResponse) -> str:
        status, _ = reasoning_status(reply)
        if status == "unverified":
            return "unverified"
        if status == "positive":
            return "reasoning"
        if len(reply.text) != 1 or reply.text not in self.pegs:
            return "format"
        return "correct" if reply.text == self.wider else "incorrect"


def load_width_design(home: Path) -> tuple[dict, dict, list[WidthTrial]]:
    settings = tomllib.loads((home / "configs/probe.toml").read_text(encoding="utf-8"))
    data = tomllib.loads((home / "data/width-development.toml").read_text(encoding="utf-8"))
    if data["id"] != "visual-width-dev-v1" or data["split"] != "development":
        raise ValueError("Expected the width development cases")
    config = {k: settings[k] for k in ("models", "pricing", "effort", "budget_usd", "max_output_tokens")}
    config.update(id=data["id"], views=["camera", "diagram"], retries=0)
    models = astra_models(config)
    scenes = []
    for row in data["isolated"]:
        small, large = row["diameters"]
        if not small < large:
            raise ValueError("Expected two increasing diameters")
        for i, sizes in enumerate(((small, large), (large, small)), 1):
            scenes.append(dict(name=f"{row['id']}-{i}", pegs=row["pegs"], diameters=sizes,
                               colors=tuple(row["colors"])))
    # With the opposite palette on the second layout, colors stay fixed on
    # B and C within each reversal pair. The two original pictures remain in the set.
    stacked = data["stacked"]
    if stacked["states"] != ["CBBCAB", "CBCBAB"] or stacked["palettes"] != [42, 16218]:
        raise ValueError("Expected the original six-disk pair and its color controls")
    for i in range(2):
        for j, state in enumerate(stacked["states"]):
            board = stacks(state)
            b, c = board["B"][1], board["C"][0]
            scenes.append(dict(name=f"stack-{i+1}-{j+1}", pegs="BC", state=state,
                               diameters=(32 + 20*b, 32 + 20*c), palette=stacked["palettes"][(i+j) % 2]))
    stimuli = [(scene, view) for scene in scenes for view in config["views"]]
    Random(data["order_seed"]).shuffle(stimuli)
    trials = [WidthTrial(model=model, view=view, **scene) for scene, view in stimuli for model in models]
    if len(trials) != 40 or len({t.id for t in trials}) != 40:
        raise ValueError("Expected exactly 40 distinct width trials")
    return config, data, trials
