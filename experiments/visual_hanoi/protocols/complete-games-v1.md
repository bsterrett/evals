# Can the Astras complete a visual Tower of Hanoi game?

Prospective protocol `visual-complete-games-v1`, 2026-12-20. GPT-6
(Codex) with GPT-6 subagents. The [study record](../notes/findings.md#complete-games-across-four-sessions)
contains the user's predictions. The [accepted design](../notes/complete-games-proposal.md)
incorporates the independent suggestions of Claude Fable 5.2 (Claude Code).
All four sessions form one study. No comparative outcomes will be inspected
between them.

## Question and decision

The primary measure is the percentage-point difference in **strict
four-disk image solves**, Astra 6.3 minus 6.2. The user's meaningful
gain is 20 points. Failure to find a gain leaves smaller differences
possible. A reversal across days weakens a claim that a version advantage
is stable. The earlier [100-distinct-start comparison](../../../docs/research/visual-hanoi.md#sample-size-and-cost-options)
remains separate.

For each of the 52 oriented four-disk starts, compare the two versions'
fractions of strict solves across two visits. Weight starts equally.
This is the net additional solves over 104 matched games. A **promising
lead** requires at least 21 net additional solves and a strictly positive
lead on each day and in the 16 previously unused mirror families. Apply
the same criteria with signs reversed to a 6.2 lead. A tie in a required
subset misses the rule. This is a prespecified decision on the measured
panel, without a population significance claim.

Report paired wins, losses, ties, both day gaps, each session, all 26
families, all 52 starts, the 64 observations from previously unused
families and each leave-one-session and leave-one-family result. Flag
dependence on individual windows or layouts. Resample 26 whole families
with replacement 10,000 times in sorted family order, seed 20261231.
Use the nearest-rank 2.5th and 97.5th percentiles of the gap to describe
sensitivity to family weights. Keep both orientations, both versions
and both days together. These percentiles are conditional on the four
windows. A paired analysis treating 104 games as independent would
ignore repeated starts, mirrors, shared endgames and possible time effects.

## Cases and allocation

Each character in a state gives the peg for one disk, smallest first.
Start from split stacks, with the largest disk off the target C. An
empty peg is allowed. Every starting position has three legal actions.
Treat an A/B swap as one family, named by the lexicographically smaller
orientation. The [frozen history](../data/game-history-v1.toml) includes
earlier game turns. Prior exposure applies to either orientation of a
start. Never drop a game because its path reaches a familiar state.

| Disks | Eligible orientations | Unseen families available | Image games per version | Text games per version |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 16 | 2 | 32 | 16 |
| 4 | 52 | 16 | 104 | 52 |
| 5 | 160 | 68 after example exclusions | 40 | 20 |

At three and four disks include every orientation, with one image
appearance on each day and one exact-text appearance across the two days.
This fixes the population instead of choosing boards on which first moves
look promising. The unused subset is the prospective check on new starts.
At five disks exclude eight previously seen families and the four
[illustrative cases](../../../docs/research/visual-hanoi.md#when-should-the-first-move-change).
Uniformly sample 40 of the remaining 68 families once each without
replacement, drawing one orientation each. This exploratory upper bracket
has 2.5-point resolution per version. There are no six-disk requests.

The [schedule](../../../src/visual_hanoi/game_schedule.py) and
[settings](../configs/complete-games-v1.toml) pin the seed, order digest
and four window starts. Per session, per model, issue 8, 26 and 10
image games and 4, 13 and 5 text games at three, four and five disks.
For each small family, use X,Y,Y,X or Y,X,X,Y in session order, balancing
orientation, palette repetition and text timing within previous exposure
groups. On one orientation reuse an identical palette across days.
On the other change at least one visible disk color. Keep a fixed
assignment of the original colors throughout a game, shared by both
models. At five disks allocate the selected orientations across sessions
by required disk, minimizing spread in summed initial distance over 256
seeded candidate assignments, with five text matches per session.

Each text game is adjacent to its same-session image match. Vary which
comes first. Distribute matched units among eight blocks with mixed
sizes and comparable optimal path lengths, shuffling the units in each
block. Balance starting models and alternate them on successive turns
within each game pair. Once one ends, finish the other at its own limit.
Both versions always start from the same board. They can subsequently
visit different states.

## Requests and scoring

Use `gpt-6.3-astra` and `gpt-6.2-astra`, low reasoning effort and 4,096
maximum output tokens. The undated IDs are those used in the previous
study. The [provider](../../../src/eval_core/providers/openai.py)
records returned identities, raw responses including usage and the
request ID header when available. Keep standard tier and no SDK retries.
An identity mismatch stops the run. An unchanged name cannot establish
that the underlying service is constant.

Each turn starts a new request with no history, tools, corrective hints
or solver information. Use [`fable_05`](../notes/prompt-candidates.toml)
and the [fixed user message](../../../src/visual_hanoi/design.py). For
images use the unnumbered 640 × 400 camera with 20-pixel diameter steps.
For text supply exact stacks bottom to top. The [game runner](../../../src/visual_hanoi/game_runner.py)
keeps state solely in the simulator. It applies accepted moves and issues
the updated state. A move is optimal if it reduces the shortest remaining
distance by one.

- **Strict success** requires reaching the goal within twice the initial
  shortest distance. Every first attempt must be a legal `MOVE X Y`
  with single spaces, distinct uppercase peg letters and no other text
  after trimming outer whitespace. Verified usage must report zero
  reasoning tokens. Keep all assigned games in the denominator.
- **Optimal success** requires strict success in the minimum moves.
  Also show the fraction solved within 1.5 times the minimum, rounded
  down. A repeated position is a diagnostic. Allow play to continue
  until the goal or a stopping rule.
- **Retry sensitivity** ends the strict path on the first positive
  count. Discard the reply, leave the state unchanged and immediately
  retry up to three times on that turn. Use the first compliant answer.
  A fourth positive ends the retry path. A known-charge refusal,
  malformed zero-count reply or illegal zero-count move ends play.
  Never retry a compliant detour. Report retry-assisted scores and
  charges separately from the strict results.

For each version and size, describe first moves by required disk,
failures, first detour, revisits, recovery after a detour, reaching a
state where the largest can transfer to C, placing it, moving it off
C again and finishing the remaining tower. Show unconditional and
phase-conditional counts. Later states are selected by prior choices.
Compare text minus image strict solve rates on the same-session
matches, and day two minus day one on the same and changed palettes.
Text also changes input length and encoding. Neither comparison isolates
an internal mechanism.

The **80% observed reliability screen** requires at least 26/32, 84/104
or 32/40 strict image solves respectively, passing each smaller tested
size too. Report the largest contiguous size for each model and the
user's one-disk criterion. If three disks fails, mark the limit unestablished.
If all pass, five is a lower bound on the sizes passing this screen.
These observations do not establish universal reliability, transfer to
other models or absence of internal computation.

## Timing and perception checks

Insert a shuffled set of 12 previous first-move images at the midpoint
of each block. Use the exact images, prompts and move checks of
[ordered-gray-v1](ordered-gray-v1.md). For 3A use original colors
and shuffled high-contrast gray, for 3C use larger-lighter and
larger-darker, for 4B and 4C use reversed colors and original gray,
and for 5A–5D use original colors. This yields 768 calls.

In blocks 2, 4, 6 and 8 include separate readings of the four 3A/3C
images. The [read system prompt](../configs/complete-games-v1.toml)
asks for a direct response under the zero-token rule. Require exactly
three peg letters in order from smallest to largest. This yields 128
calls. Do not feed readings back. Never retry a diagnostic. Count
positive reasoning, refusal, illegal moves or invalid replies as
failures. Record exact answers and whether they match the state or
move implied by swapping ranks 1 and 2. These are selected cases.

The [analysis](../../../src/visual_hanoi/game_analysis.py) records each
model's 32 block success totals out of 12, range and sample variance.
For each image and session compute the success rate out of eight.
Sum the squared differences from the image's overall rate across
the 48 combinations. Compare with 10,000 seeded shuffles of intact
blocks into four groups of eight, using the same permutation for both
models, seed 20261230. Report (1 + number at least as large) / 10,001.
Keeping blocks together preserves shared fluctuations that independent
per-image shuffles could destroy. This diagnostic assumes interchangeable
blocks. With only four windows, show the actual sequences and changes
in timing, usage and metadata. It cannot diagnose a model swap. Earlier
results supply historical context only. These checks never enter game
scores.

## Operations

Use the [four-window command](../README.md#complete-games-across-four-sessions)
under one approval and [shared ledger](../../../docs/accounting.md).
The total ceiling is **$75**, including retries and all checks. At
earlier average rates the central workload is about $41. The frozen
sample needs 8,572 generations for optimal play, about $32, or 16,248
at twice the shortest lengths with no retries, about $60. Longer
outputs and retries can exceed this. The next reservation must fit
both limits. Do not spend toward a target.

Use a clean pushed revision, verify the manifest and lock the study
against concurrent writers. Start within the first 30 minutes of
each scheduled time. Do not initiate new turns outside the four-hour
window. Preserve actual start times in the event log. Reconstruct
state by replaying the settled prefix locally, reconciling every charge
before opening new requests. Never resend a settled generation. Missing
or inconsistent usage, a provider error, truncation, budget failure,
unresolved charge, missed start or an inconsistent checkpoint stops
the study for inspection. Follow the shared recovery procedure before
resuming known unsent work within the same window. No automatic
replacement sessions. An incomplete panel is inconclusive.

Review only progress, operational integrity and spending between windows.
After the fourth, show raw transcripts to the user before interpreting
results. Preserve images, log, software identity and checksums locally.
