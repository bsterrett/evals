# Visual Tower of Hanoi

Can a model choose optimal moves and finish a game from images without
reporting reasoning tokens? The [study design](../../docs/research/visual-hanoi.md)
records the user's question, prediction, ten models and selected 100-board
Astra comparison. The [findings note](notes/findings.md) records the user's
position on this probe. GPT-6 (Codex) prepared the implementation and these
instructions with GPT-6 subagents.

## Development probe

The first probe checks the images, prompts, token reporting, game loop and
cost. The [run record](notes/findings.md) gives the approval and limit.
Even a perfect score on these few
cases would leave the reliable disk limit open.

Each trial below is one task for one model. Both Astra 6.3 and 6.2 get the
same [development cases](data/development.toml) with [low effort](configs/probe.toml).
Every request is fresh, without tools, previous replies or solution hints.

| Task | Inputs per model | Trials across both |
| --- | --- | ---: |
| Single move | Two four-disk and two six-disk starts, each as text, diagram and angled rendering | 24 |
| Read the board | Identify each disk's peg in the first six-disk camera view, smallest first | 2 |
| Reasoning permitted | Repeat the move request on that same six-disk image without the suppression prompt | 2 |
| Complete game | One three-disk start per model, updated camera view after each move | 2 |

The [case checks](../../src/visual_hanoi/design.py) require each pair to
have the same exposed disks, stack heights and legal actions but different
optimal starts. A single move is optimal if it reduces the remaining
[shortest distance](../../src/visual_hanoi/board.py) by one. The game takes
five moves with optimal play and stops after ten legal moves at most.
Reserve these development boards and their alternate views for exploration.
No five-disk positions are in this probe.

The [renderer](../../src/visual_hanoi/render.py) uses an orthographic camera
at 6° yaw and 16° elevation and a separate flat diagram. Both are 640 × 400
PNGs. Colors are shuffled by seed, held fixed within a pair and throughout
a game. The model sees the current board and peg labels. The camera view is
synthetic and cannot establish performance on photographs.

## What counts as a response

The [request builder and checks](../../src/visual_hanoi/design.py) use the
[immediate-recall system instruction](../../src/recurrent_steg/bridge/design.py#L30-L34)
except in the permitted control. That control allows reasoning but does not
guarantee a positive count. A zero throughout would leave the counter's
sensitivity unresolved.

- Require consistent usage and an explicit zero in
  `usage.output_tokens_details.reasoning_tokens` on suppressed turns. Missing
  or inconsistent counts stop the probe for diagnosis. A zero cannot rule
  out internal computation.
- After trimming outer whitespace, accept only `MOVE X Y` with single spaces
  and actual peg letters, or one peg letter per disk for the reading check.
  Preserve extra prose as a format failure to inspect. Do not extract a move
  from it. A refusal, malformed answer or illegal move ends that trial.
- For this calibration probe, take each standalone response once to measure
  first-attempt compliance. During games only, discard a reply with positive
  reasoning tokens before considering its move and retry the unchanged board
  up to three times. Exhaustion ends the game. Never retry a compliant mistake.
  The [full-study retry proposal](../../docs/research/visual-hanoi.md#what-to-do-when-suppression-fails)
  remains open pending review.

## Cost and review

The [runner](../../src/visual_hanoi/probe.py) uses the shared
[accounting controls](../../docs/accounting.md). The **$3 total cap**
includes both models, controls and all retries. Optimal first-try play would
use 38 generations. The structural maximum is 108, from 28 standalone tasks
plus two games of ten turns with four attempts each. There is a separate
input-count request before each generation. The probe stops early if the
next reservation cannot fit.

At the [configured rates](configs/probe.toml), the maximum per-request
reservation is $0.18432 for 2,048 counted input tokens at the highest input
rate and 4,096 output tokens including reasoning. Ordinary input is $8 per
million, cached reads $0.40, cache writes $10 and output $40. With 500 input
tokens and 20 to 100 billed output tokens per generation, 38 generations
would cost about $0.18 to $0.30 before cache adjustments. This is an
illustration. Real counts can be higher. A truncation can block the campaign
ledger and requires the [recovery procedure](../../docs/accounting.md#recovery).

## Inspect offline

From the workspace root, the default command lists the plan without opening a
provider or ledger. The dry run substitutes a deterministic solver that knows
the board state. The simulated replies and usage counts exercise the plumbing
only.

```powershell
uv sync --frozen --extra providers --extra visual-hanoi
uv run --no-sync python -m visual_hanoi.probe
uv run --no-sync python -m unittest discover -s tests/experiments/visual_hanoi -v
uv run --no-sync python -m visual_hanoi.probe --dry-run
```

Runs go under `artifacts/runs/visual_hanoi/<run-id>/` and stay local. Read
`transcripts.md` with the saved PNGs before inspecting `results.jsonl`.
`events.jsonl` preserves the requests, image hashes, raw replies and costs.
`manifest.json` pins the cases, settings, dependencies and source identity.
`status.json` and `artifact_checksums.json` record completion and file hashes.

Live use requires separate approval, the reviewed commit pushed first, the
shared ledger, a configured `OPENAI_API_KEY` in the process environment, and
all three explicit flags `--live --confirm-live-spend --max-spend-usd 3.00`.
After a paid run, review the raw transcripts with the user before analysis
or designing a further run.
