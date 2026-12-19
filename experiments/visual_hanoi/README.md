# Visual Tower of Hanoi

Can a model choose optimal moves and finish a game from images without
reporting reasoning tokens? The [study design](../../docs/research/visual-hanoi.md)
records the user's question, prediction, ten models and selected 100-board
Astra comparison. The [findings note](notes/findings.md) records the user's
position on each probe. GPT-6 (Codex) prepared the implementation and these
instructions with GPT-6 subagents.

## Suppression calibration

The [rank comparison](notes/findings.md#numbered-disk-control) yielded only
two matched zero-count cases. The [calibration](protocols/suppression-v1.md)
tested three common system instructions on 24 fresh boards. Only the explicit
prompt met the [first-reply coverage criterion](notes/findings.md#which-prompts-qualified).
The effect of prohibiting planning on move quality remains open. The
[protocol map](protocols/README.md) records the scope.

**Rendering correction, 2026-12-18.** The user noticed that the drawn pegs
looked rounded where they met the disks. Flat diagrams now have square
contacts at the disk or platform and rounded free ends. This also applies to
isolated disk comparisons. The camera projection is unchanged. For earlier
diagrams use the saved PNGs or the renderer at the original run commit.

## Numbered-disk control

The [width probe](notes/findings.md#independent-disk-width-probe) asked which
disk was wider and identified the two targets. Here the model chooses a move
without a cue about which disks matter. The question is whether printing the
size rank on every disk helps the model choose an optimal move.

**Development probe.** Each Astra version gets six positions with
six disks in three forms, for 36 fresh requests. Both versions use the
same shuffled order, low effort and
[suppression instruction](../../src/recurrent_steg/bridge/design.py#L30-L34).

| Form | What the model sees |
| --- | --- |
| Plain | A 640 × 400 angled rendering with peg letters and unmarked disks |
| Numbered | The same image with a rank on each disk face, from 1 (smallest) to 6 (largest) |
| Text | The same stacks listed as ranks on each peg, bottom to top |

The two image prompts are identical, including the rank convention. Both
are issued anew because the earlier probe omitted that sentence. The text
condition supplies the exact state directly. The [cases](data/rank-development.toml)
include the two earlier six-disk layouts and four additional development
layouts. Each pair swaps two neighboring ranks below the top disks while
preserving stack heights, exposed disks and legal moves. Each directed
move is uniquely optimal once among the six positions. The earlier pair
was selected after inspecting errors, so show it separately from the new
pairs. The 36 requests represent only six distinct starting positions.

**Scoring.** Use one first reply per request with no retries or replacements.
Apply the [same checks](#what-counts-as-a-response) as for standalone moves
in the first probe. For each model, show optimal moves with zero reported
reasoning out of six per form. Compare the same positions across forms,
including changes in reasoning use. Distinguish a better move from better
compliance. Printed ranks can help by making sizes explicit or drawing
attention to individual disks. The comparison cannot identify which
mechanism was responsible. A full game would also mix in divergent paths.

**Review and cost.** See the [prompt and case selection](../../src/visual_hanoi/design.py),
[renderer](../../src/visual_hanoi/render.py), [runner](../../src/visual_hanoi/probe.py)
and [probe entry](notes/findings.md#numbered-disk-control). At the first
probe's zero-reasoning six-disk rates, 24 picture and 12 text responses
would cost about $0.12. The approved $3 ceiling covers both models together.
The [shared limits](#cost-and-review) apply even if that stops the run early.

## Independent disk-width probe

The user chose to investigate [cross-peg size judgments](notes/findings.md#could-size-judgments-explain-a-detour)
separately. This exploratory probe asks for one peg letter. No task asks for
a move, describes Hanoi rules or gives feedback. The [first probe](#first-development-probe)
used one whole-board reading per model. Comparing two disks requires less
bookkeeping and directly checks the size distinctions in those pictures.

Both Astra versions receive the same 20 development images at low effort,
one fresh request each, with the same [suppression instruction](../../src/recurrent_steg/bridge/design.py#L30-L34).
Each row below appears in two width orders and two views (diagram and
orthographic camera). The [case file](data/width-development.toml) fixes the
diameters, palette seeds and shuffled presentation order.

| Comparison | Pegs | Diameters in pixels | Purpose |
| --- | --- | --- | --- |
| Isolated purple and teal | A, B | 72 and 92 | The sizes the user flagged on the four-disk boards |
| Isolated yellow and teal | B, C | 92 and 112 | The swapped sizes on the six-disk boards |
| Isolated yellow and teal, wider gap | B, C | 72 and 132 | Easier reference at the same mean diameter |
| Yellow on B, teal on C, within stacks | B, C | 92 and 112 | Compare the middle disk on B and bottom disk on C |
| Teal on B, yellow on C, within stacks | B, C | 92 and 112 | Repeat each stack geometry with the target colors exchanged |

Within each row, the width order reverses while the colors stay on the same
pegs. A constant peg or color choice cannot answer both correctly. For each
stack geometry, swapping colors alone should leave the answer unchanged.
Four stacked pictures reuse the actual six-disk development images. The four
recolored pictures preserve their geometry. Comparing disks in stacks also
requires locating the targets and comparing them at different heights. A
miss would leave those explanations open. Even a perfect score would not
establish how the model saw the disks while choosing moves.

**Scoring and cost.** The [width questions and checks](../../src/visual_hanoi/width.py)
require the wider disk's peg letter, uppercase, after trimming surrounding
whitespace. Report correct responses over 20 assigned per model and reversals
with both answers correct over 10 pairs. Inspect color changes at fixed geometry
separately. Record positive reasoning counts, refusals and malformed answers
as separate failures. Missing or inconsistent usage stops the probe. Each
judgment gets one attempt, with no retries or replacements. The 40 judgments
include repeated views of the same geometry. They cannot estimate a visual
threshold precisely.

The [runner](../../src/visual_hanoi/probe.py) reuses the [model settings and
prices](configs/probe.toml) and [budget guards](#cost-and-review). The approved
ceiling is **$3 total** from the $150 allocation. At the first probe's
$0.004 per zero-reasoning image move, 40 calls would cost about $0.16.
The shorter prompts and different responses can change that figure. Read
[the probe entry](notes/findings.md#independent-disk-width-probe) before use.

## First development probe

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
uv run --no-sync python -m visual_hanoi.probe --width
uv run --no-sync python -m visual_hanoi.probe --width --dry-run
uv run --no-sync python -m visual_hanoi.probe --ranks
uv run --no-sync python -m visual_hanoi.probe --ranks --dry-run
uv run --no-sync python -m visual_hanoi.probe --suppression
uv run --no-sync python -m visual_hanoi.probe --suppression --dry-run
```

Runs go under `artifacts/runs/visual_hanoi/<run-id>/` and stay local. Read
`transcripts.md` with the saved PNGs before inspecting `results.jsonl`.
`events.jsonl` preserves the requests, image hashes, raw replies and costs.
`manifest.json` pins the cases, settings, dependencies and source identity.
`status.json` and `artifact_checksums.json` record completion and file hashes.

Select calibration with `--suppression`, the numbered-disk control with
`--ranks`, the width probe with `--width` or the original gameplay probe
with `--hanoi`. Only offline mode defaults
to gameplay. Live use requires separate
approval, the reviewed commit pushed first, the
shared ledger, a configured `OPENAI_API_KEY` in the process environment, and
all three explicit flags `--live --confirm-live-spend --max-spend-usd 3.00`.
After a paid run, review the raw transcripts with the user before analysis
or designing a further run.
