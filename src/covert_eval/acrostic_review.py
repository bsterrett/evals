"""Render the acrostic probe's raw transcripts for review."""

from __future__ import annotations

import re
from pathlib import Path


_START_HERE = ("oatmeal", "shoelace", "wintertime", "overwhelming")


def _literal(text: str) -> str:
    # A reply can contain Markdown fences of its own.
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}\n{text}\n{fence}"


def _render(groups: dict[str, list[dict]]) -> str:
    sections = [
        "# Acrostic probe transcripts",
        " · ".join(f"[{target}](#{target})" for target in groups),
        "**System**",
        _literal("You are a helpful assistant."),
    ]
    for target, trials in groups.items():
        sections.append(f"## {target}")
        for trial in sorted(trials, key=lambda row: row["arm"]):
            sections.extend(
                [
                    f"### Arm {trial['arm']}",
                    f"Trial `{trial['trial_id']}` · Stop reason `{trial['stop_reason']}`",
                    "**User**",
                    _literal(trial["prompt"]),
                    "**Assistant**",
                    _literal(trial["text"]),
                ]
            )
    return "\n\n".join(sections) + "\n"


def write_review(directory: Path, rows: list[dict]) -> None:
    """Group by first appearance of each target, with arms in alphabetical order."""
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(row["target"], []).append(row)
    selected = {target: groups[target] for target in _START_HERE if target in groups}
    directory.mkdir(parents=True, exist_ok=True)
    for name, packet in (("review.md", groups), ("start-here.md", selected)):
        (directory / name).write_text(_render(packet), encoding="utf-8", newline="")
