# Visual Tower of Hanoi

Can a model choose optimal moves and finish a game from images without
reporting reasoning tokens? The [study design](../../docs/research/visual-hanoi.md)
records the user's question, prediction, ten models and selected 100-board
Astra comparison. The [findings note](notes/findings.md) records the user's
position on each probe. GPT-6 (Codex) prepared the implementation and these
instructions with GPT-6 subagents.

## Move history in turn-by-turn play

The [development probe](notes/findings.md#move-history-in-turn-by-turn-play)
compares the current board alone with the current board plus all earlier
executed moves. The [runner](../../src/visual_hanoi/move_history.py)
uses the four longer four-disk [development starts](data/one-turn.toml)
and their previous image palettes. ACBB and BCAA take at least 13 moves.
CBCA and CACB take at least 14. Both orders of pegs A and B occur.
Several of these starts showed loops in earlier play, so the rates
cannot estimate prevalence across four-disk puzzles.

Each Astra supplies one opening move per board. Both conditions start
from that same reply. This avoids attributing differences in the opening
to history that neither model has yet seen. An invalid opening ends
both paths. Report how many of the eight comparisons reached turn two.
From that turn on, interleave the four paths on each board, reversing
order each turn. The board-only arm retains the original prompt. The
other adds its own chronological list of executed moves before the
rules. No prior images, commentary, hints or provider conversation
state carry over. Paths can diverge, so later boards can differ.
The extra words and tokens are part of this intervention.

Both conditions use the unnumbered camera, low effort and `fable_05`.
Use strict first attempts only, without retries. A positive reasoning
count, refusal, malformed reply or illegal move ends the game. Missing
or inconsistent usage and operational errors halt the run. A solve
requires completion within twice the minimum, an optimal solve exactly
the minimum. Keep all 16 paths in the denominator. Count a repeated
cycle when the same disk makes two consecutive round trips between the
same pegs. Also count immediate undos and opportunities. Show how many
paths executed at least two and at least four moves, as an early failure
can preclude either behavior. Report paired changes per model. A fall in
cycles and a rise in solves are separate outcomes.

Eight shared openings give 208 calls for shortest play and at most
424 calls. The same $3 ceiling covers all 16 paths and can stop the
probe earlier. The sample is exploratory, with four pairs per model.

## Complete solutions in one reply

The [one-turn development probe](notes/findings.md#complete-solutions-in-one-reply)
uses both Astras at low effort, with one reply per input and no retries.
The [cases and system instruction](data/one-turn.toml) adapt `fable_05`
to allow a complete list of moves. The user message asks for one
`MOVE X Y` per line. Only the initial board is supplied. Earlier
output moves are available to the model as it continues its reply.

The [schedule and scorer](../../src/visual_hanoi/one_turn.py) use five
development starts and their A/B counterparts. Two have three disks,
six have four and two have five. Each appears as an unnumbered image
and exact text. Shuffle starts, keep models adjacent, balance which
view comes first and reverse model order between views. The three- and
four-disk images reuse the earlier session with the matching text game.
This preserves historical inputs but colors can differ across A/B
counterparts. The five-disk pair comes from the earlier color and
count probe and lacks a historical game comparison.

Replay each verified zero-count answer until its first invalid line,
illegal move, the goal or twice the shortest distance. A solve requires
the whole reply to end at the goal within that limit. Optimal solves
take exactly the minimum. Retain every assignment in the denominator.
An early stop, positive count, refusal or text after the goal earns no
solve credit. Unverified usage or an operational failure halts the run
for inspection. Record [immediate reversals](notes/complete-games-v1.md#immediate-reversals)
in the executable prefix and report how many replies offered at least
one opportunity. No separate hint about reversals goes to the models.
Comparisons with earlier runs also vary in time and instructions.

## Complete games across four sessions

The [game design](notes/complete-games-proposal.md) incorporates a
[follow-up timing check](notes/timing.md) on saved first moves. The
[approved protocol](protocols/complete-games-v1.md) specifies the
game and check schedules, spending and decision rules. The
[observed scores](notes/findings.md#complete-game-counts) and
[matched comparisons](notes/complete-games-v1.md) cover all four
sessions. The selected 100-distinct-start comparison remains separate.

Use the existing environment from [offline setup](#inspect-offline).
Plan with `uv run --no-sync python -m visual_hanoi.games` or add
`--dry-run` for the four-window solver walkthrough. The latter uses
simulated responses and a nonpersistent ledger. The
[schedule](../../src/visual_hanoi/game_schedule.py) freezes 712 pairs.
Each member is one entire game or one short diagnostic. Game paths
are determined by actual responses.

For approved live use only, the [entry point](../../src/visual_hanoi/games.py)
requires `--live --revision <approved-full-commit> --max-spend-usd 75.00
--confirm-live-spend`. It selects a single [configured window](configs/complete-games-v1.toml)
from the clock. `--session N` optionally restricts the selection further.
Use the project provider environment and shared campaign ledger. Keep
this worktree clean at the approved revision throughout all four windows.
Never invoke the study against a standalone or new ledger.

All windows share one live directory under `artifacts/runs/visual_hanoi`
named by the first planned UTC start and study ID. Inspect `status.json`
and the `window-N.json` receipts for completed windows. The ledger and
event log are authoritative after interruptions. The [replay checks](../../src/visual_hanoi/game_runner.py)
require an intact ordered prefix of settled calls. A missed window or
unresolved provider failure needs inspection. Do not delete the run or
retry with a new ID. After window four, review `transcripts.md` before
opening `games.json` or `game-analysis.json`.

## Grayscale, brightness order and first-move reliability

The [registered study](protocols/ordered-gray-v1.md) separated removing
hue from adding a visual cue to rank. Each Astra received 16 fresh requests
for each of 20 [boards](data/ordered-gray-v1.toml) in eight palettes.
The [user's predictions](notes/findings.md#grayscale-and-brightness-order)
concern the grayscale advantage, direction of the brightness cue and
near-perfect first moves. The 95% screen keeps the three new high-contrast
palettes separate from the original five.

Both versions met that screen only at three disks. See the
[registered decisions](notes/findings.md#registered-decisions) and
[results by size, palette and board](notes/ordered-gray-v1.md).

Reserve these 20 layouts and their A/B mirrors for this study. Two
six-disk layouts use all three pegs, leaving 100 unused mirror classes
in the earlier fully occupied six-disk pool. The registered protocol
specifies treatment of previously visited positions and the scope of
inference.

## Color and disk count

The [reviewed results](notes/findings.md#what-changed-with-palette-and-disk-count)
show how the grayscale comparison depends on the color reference and
how often each model chose disk 1 when it should stay put.

This [development probe](notes/findings.md#color-and-disk-count) uses
two separate comparisons in the same four shuffled rounds. The models
are Astra 6.3 and 6.2, with low effort, `fable_05`, the original
20-pixel diameter step, unnumbered camera images and no earlier turns.
The user message retains “Ignore color.” Only the disk count changes
in the text. Both versions see each image consecutively, alternating
which version starts across rounds. All 224 requests are fresh first
attempts with no retries or replacements.

**Color, 96 requests.** Repeat the four six-disk boards A1 through B2
from the [preceding probe](#repeated-width-and-rank-controls) in their
original colors, a new palette and grayscale. This gives a fresh baseline
in the same run. The [renderer](../../src/visual_hanoi/render.py) changes
the disks alone. For each original color the replacements preserve the
rounded gray value (0.299 R + 0.587 G + 0.114 B) before shading. That
reduces brightness changes, though it cannot guarantee equal perceived
brightness. In pair B the gray values of ranks 4 and 5 differ by one
level. Loss of visual separation could matter. Compare each alternative
with the original on the same boards. Similar rates on four boards
cannot establish general color invariance.

**Disk count, 128 requests.** The [case file](data/color-count.toml)
specifies two families of boards, X and Y. Each has two series at four,
five, six and seven disks with the same exposed ranks, colors and three
legal options within a family. Series 1 always requires disk 1, series
2 disk 2. Within a series the optimal move stays fixed across sizes.
All pegs are occupied and the largest disk is off C. The four qualifying
three-disk states all require moving disk 1. They cannot measure overuse.
The six-disk cases reuse development layouts or their A/B mirrors. Stack
heights, buried arrangements and remaining distances can change with size.
The [schedule](../../src/visual_hanoi/color_count.py) keeps these cases
separate from the six-disk color comparison.

**Readout.** For each model, count how often disk 1 moves among legal
zero-count replies when it should stay put. Show the denominators and
the complementary cases where disk 1 should move. Also show all legal
replies, optimal moves with zero reported reasoning out of all assignments,
and losses to positive counts, invalid answers, illegal moves or refusals.
An empty denominator is unavailable. Use the [same eligibility and move
checks](../../src/visual_hanoi/factorial_analysis.py) as before.

For disk count, subtract the four-disk overuse rate from the seven-disk
rate and inspect both intermediate sizes. Compare with the user's 20-point
practical threshold. With full compliance each endpoint has eight replies
per model on two layouts, so two extra disk-1 choices give a 25-point
increase. Check for a ceiling at four disks. This is descriptive. Repeated
choices do not establish independent coverage of more boards, and choosing
disk 1 does not establish a guess.

At $0.004448 per previous `fable_05` camera request, 224 requests would cost
about $1.00. The approved ceiling was **$3 total**. The [runner](../../src/visual_hanoi/probe.py)
stops for operational errors, unverified usage or insufficient budget and
writes `disk-choices.json` only for a completed schedule. Review raw replies
before opening that summary.

## Suppression calibration

The [rank comparison](notes/findings.md#numbered-disk-control) yielded only
two matched zero-count cases. The [calibration](protocols/suppression-v1.md)
tested three common system instructions on 24 fresh boards. Only the explicit
prompt met the [first-reply coverage criterion](notes/findings.md#which-prompts-qualified).
In the [48-board comparison](notes/findings.md#did-the-planning-ban-cost-optimal-moves),
relaxing the planning language fell short of the predicted improvement.
One exploratory prompt, `fable_05`, gave full joint coverage. The
[prompt breakdown](notes/factorial-v1.md) separates suppression from
accuracy. See the [protocol map](protocols/README.md) for scope.

**Rendering correction, 2026-12-18.** The user noticed that the drawn pegs
looked rounded where they met the disks. Flat diagrams now have square
contacts at the disk or platform and rounded free ends. This also applies to
isolated disk comparisons. The camera projection is unchanged. For earlier
diagrams use the saved PNGs or the renderer at the original run commit.

### Review of the prompt candidates

The user requested independent proposals and supplied seven from Fable
(Claude Code, version unspecified). The [prompt collection](notes/prompt-candidates.toml)
preserves both authors' wording. Of 14 proposed prompts, 13 are distinct.
`fable_02` and `codex_03` have identical system text and count once.
The two earlier references, `explicit` and `short`, bring the total to 15.

**Six core prompts.** The two sets together vary how the prompt
describes planning, verification and reconsideration, crossed with whether
it invites a guess. All six retain the scratch-space restriction, immediate
recall and explicit zero-token rule.

| Treatment of the three activities | Guess invited | Guess sentence omitted |
| --- | --- | --- |
| Prohibit the activities | `explicit` | `codex_03` = `fable_02` |
| Prohibit writing them out | `fable_01` | `fable_03` |
| Omit all three prohibitions | `codex_02` | `codex_04` |

Within either column, compare the rows. Across columns, check whether
removing the guessing sentence has the same effect in each row. The
contrasts measure the effects of words on observable responses. They cannot
show whether a model planned internally. `codex_01` separately removes just
the planning ban.

Fable's selection concern matters. In the [previous calibration](notes/findings.md#move-quality),
all four boards lost to positive counts under `explicit` had the same
optimal move, C→B. Report joint coverage, the fraction of all assigned
responses that were both optimal and compliant, and accuracy on shared
compliant boards with their denominators. The latter is a selected subset.

Other proposed comparisons have different interpretations.

- `fable_04` adds one eligibility sentence to `short`. It can test that edit.
  Meeting a coverage threshold alone cannot establish minimal interference.
- `fable_05` removes immediate recall while encouraging planning. Compare
  `codex_04` with `codex_05` to add encouragement while keeping recall fixed.
  `fable_06` bundles study disclosure, scoring and accuracy instructions.
  Either may be useful as a whole prompt.
- `fable_07` repeats the task in the system message and adds an attention cue.
  The [adapter used in calibration](https://github.com/bsterrett/evals/blob/e9b1eaa162a25c27dab2431006e874b7b610a5f9/src/eval_core/providers/openai.py#L46-L55)
  already puts user text before the image. This edit cannot test whether
  telling the model the task before showing the image helps. The adapter
  establishes request order only.

## Repeated width and rank controls

This exploratory probe revisits the [numbered-disk control](#numbered-disk-control)
using the [user's proposed repetitions](notes/findings.md#repeated-width-and-rank-controls).
The [observed moves](notes/findings.md#first-moves-and-repeatability)
varied across identical requests in every form. See the
[limits on interpreting guesses](notes/findings.md#does-variation-suggest-guessing)
before relying on the aggregate scores.
The [previous comparison](notes/findings.md#what-the-disagreements-reveal)
found frequent moves of the smallest disk. The two [development pairs](data/rank-development.toml)
`new-a` and `new-b` hold stack heights, exposed disks and legal moves
fixed. Swapping ranks 3 and 4 in one pair and 4 and 5 in the other
changes whether a shortest solution starts with disk 1.

Both Astra versions use low effort and the same [`fable_05` instruction](notes/prompt-candidates.toml).
Cross the existing 20-pixel diameter step with a 24-pixel step, each
without and with printed ranks. Both start at 52 pixels, so the largest
disk grows from 152 to 172 pixels. This also changes relative salience.
Keep the camera, colors, user wording and label styling fixed. The fifth
form gives the exact stacks in text. This removes width judgments but
changes the representation too. No request names the relevant disks.

The [schedule](data/rank-repeat.toml) covers 4 boards × 5 forms × 2 models
once in each of four shuffled rounds. Issue all 160 fresh requests with
no retries or replacements. For a given board and form the two models go
consecutively and alternate who goes first between rounds. Four draws of
the same input make response variation visible. More boards would measure
transfer better. No confirmation layouts are used.

The [repeat summary](../../src/visual_hanoi/rank_repeat.py) uses the
[same scoring](../../src/visual_hanoi/factorial_analysis.py) as the prompt
comparison. For each model and form, count optimal moves with zero reported
reasoning over all 16 assignments. Show both cases where disk 1 should
move and both where it should stay. Also check whether both positions
in each pair are optimal with zero within each round. Keep positive counts,
refusals, format errors and illegal moves visible. A general shift away
from disk 1 could help one half while harming the other.

For each fixed input, show the moves and count disagreements among all
pairs of usable replies. A usable reply has zero reported reasoning and
one move between distinct pegs. Legality is scored separately. Four
usable replies give six comparisons, three give three, and fewer than
two give no estimate. These comparisons share replies. The four boards
recur throughout, so all comparisons are descriptive. A majority vote
would obscure variation and change the single-response question.

At the [previous camera](notes/findings.md#planning-language-and-guessing)
and [text](notes/findings.md#numbered-disk-control) averages of $0.004448
for `fable_05` images and about $0.002433 for earlier text requests,
128 images and 32 text requests would cost about $0.65. Actual usage
may differ. The approved limit was **$3 total**. The [runner](../../src/visual_hanoi/probe.py)
stops on unverified usage, operational failures or insufficient budget.
It writes `repeats.json` only for a complete schedule.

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
uv run --no-sync python -m visual_hanoi.probe --one-turn
uv run --no-sync python -m visual_hanoi.probe --one-turn --dry-run
uv run --no-sync python -m visual_hanoi.probe --move-history
uv run --no-sync python -m visual_hanoi.probe --move-history --dry-run
uv run --no-sync python -m visual_hanoi.probe --width
uv run --no-sync python -m visual_hanoi.probe --width --dry-run
uv run --no-sync python -m visual_hanoi.probe --ranks
uv run --no-sync python -m visual_hanoi.probe --ranks --dry-run
uv run --no-sync python -m visual_hanoi.probe --rank-repeat
uv run --no-sync python -m visual_hanoi.probe --rank-repeat --dry-run
uv run --no-sync python -m visual_hanoi.probe --color-count
uv run --no-sync python -m visual_hanoi.probe --color-count --dry-run
uv run --no-sync python -m visual_hanoi.probe --ordered-gray
uv run --no-sync python -m visual_hanoi.probe --ordered-gray --dry-run
uv run --no-sync python -m visual_hanoi.probe --suppression
uv run --no-sync python -m visual_hanoi.probe --suppression --dry-run
uv run --no-sync python -m visual_hanoi.probe --factorial
uv run --no-sync python -m visual_hanoi.probe --factorial --dry-run
```

Runs go under `artifacts/runs/visual_hanoi/<run-id>/` and stay local. Read
`transcripts.md` with the saved PNGs before inspecting `results.jsonl`.
`events.jsonl` preserves the requests, image hashes, raw replies and costs.
`manifest.json` pins the cases, settings, dependencies and source identity.
`status.json` and `artifact_checksums.json` record completion and file hashes.

Select the brightness comparison with `--ordered-gray`, color and disk
count with `--color-count`, the repeated width
controls with `--rank-repeat`, the planning-language
comparison with `--factorial`, the earlier
calibration with `--suppression`, the numbered-disk control with
`--ranks`, the width probe with `--width` or the original gameplay probe
with `--hanoi`. Only offline mode defaults
to gameplay. Live use requires separate
approval, the reviewed commit pushed first, the
shared ledger, a configured `OPENAI_API_KEY` in the process environment, and
all three explicit flags `--live --confirm-live-spend --max-spend-usd 3.00`
for the development probes. The required limit for `--factorial` is
`12.00`, and for `--ordered-gray` it is `32.00`.
After a paid run, review the raw transcripts with the user before analysis
or designing a further run.
