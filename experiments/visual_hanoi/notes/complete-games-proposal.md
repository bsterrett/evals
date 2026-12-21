# Can the Astras finish the games they start well?

**Proposed study for review, 2026-12-20.** GPT-6 (Codex) with GPT-6
subagents, synthesizing the earlier Codex proposal and the independent
review by Claude Fable 5.2 (Claude Code) supplied by the user. This
document authorizes no spending, scheduling or execution.

**Recommendation.** Play complete games from three to five disks at
low effort under the same suppression instruction. Give both Astras the
same starts, alternate their calls, and compare images with exact text
in all four sessions over two days. Include repeated images and separate
board-reading checks. Budget about **$41**, with a proposed **$75 total
ceiling**. Expect roughly 6½ hours of active calls over the two days.

The primary question is whether Astra 6.3 solves materially more four-disk
image games than 6.2 without any reported reasoning or replacement moves.
We also want to know whether the gap recurs across days, whether either
version solves optimally, and where unsuccessful games go wrong.

## Why this comes next

The [original question](../../../docs/research/visual-hanoi.md#prospective-hypothesis-and-prediction)
is about completing games. So far both versions completed the same
[one short game](findings.md#first-development-probe) under an earlier
prompt. On the [five standard palettes](ordered-gray-v1.md#reliability-by-disk-count),
both versions cleared the 95% first-move screen only at three disks.
The four-disk gap was 13.4 points, but just four layouts contributed
those scores. At five disks the versions differed especially in how often
they moved disk 1 when it should stay put.

Enumerating the eligible starts and following their shortest paths gives
the following counts. These are solver calculations, not model turns.

| Disks | Eligible starts | Total moves across shortest paths | After largest reaches C | Before or on that move, requiring disk 3 or larger | Either of these situations |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 16 | 94 | 48 | 16 | 64/94 |
| 4 | 52 | 654 | 364 | 86 | 450/654 |
| 5 | 160 | 4,150 | 2,400 | 478 | 2,878/4,150 |

The latest study tested first moves with the largest off C and only
disk 1 or 2 optimal. Fable's simulation assigns later states a difficulty
based on the largest disk still out of place, with a minimum of three.
It gives all larger-disk decisions the disk-2 rate. About 69% of moves
on optimal four- and five-disk paths fall outside the original calibration
on at least one of those dimensions. Use the simulation for workload
scenarios. Give its predicted solve rates no role in the success criteria.

### What changed between the proposals

| Decision | Synthesis and reason |
| --- | --- |
| Reasoning | Adopt Fable's text comparison first. My original proposal included removing suppression at low effort. That contrast changes wording, and actual reasoning use would still be self-selected. Establish the complete-game baseline first. |
| Board coverage | Keep the shared proposal to cover every eligible 3- and 4-disk start. Add Fable's sample at 5 to bracket the decline. Keep game phases, loops and recovery from the original Codex proposal. |
| Timing | Use Fable's four sessions. Put both models, all sizes, image and text in every session. Repeat some palettes exactly across days. |
| Color and reading | Include the exact images that changed, plus separate requests to read the three-disk boards. Random colors in games alone cannot explain a particular failure. |
| Scoring | Keep strict first attempts primary. Continue a separate recovery score when a positive reasoning count triggers a retry. |
| Inference | Treat repeated starts and mirrors as related. Keep the [100-start study](../../../docs/research/visual-hanoi.md#sample-size-and-cost-options) separate. |

The strongest alternative is a timing-only replication. It could sample
more time windows for the same cost. The existing evidence warrants
measuring stability now, but it does not tell us that instability dominates
the difference between versions. Interleaving shared checks with complete
games addresses that question under actual gameplay conditions.

## 528 games plus 896 short checks

Each entry in the game columns is **per model**. A matched game pair
means one game for each version from the same start and representation.

| Disks | Image games | Text games | Image pairs per session | Text pairs per session |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 16 starts × 2 = 32 | 16 | 8 | 4 |
| 4 | 52 starts × 2 = 104 | 52 | 26 | 13 |
| 5 | 40 starts × 1 = 40 | 20 | 10 | 5 |
| **Total** | **176** | **88** | **44** | **22** |

Use the same 640 × 400 unnumbered camera, disk spacing, move rules, goal C,
low effort and [`fable_05`](prompt-candidates.toml) in image and text games.
The text condition replaces the picture with exact stacks, bottom to top.
At every turn supply only the current state and fixed instructions in a
new request. Apply the chosen legal move in the simulator. No move history,
solver hints, correction or per-turn score reaches the model. This tests
closed-loop play. Producing the entire move list in one reply is a
separate capability.

### Selecting starts

Use split stacks, largest disk off C, allowing an empty peg. The population
size is 2 × 3^(n−1) − 2. Swapping A and B preserves the goal and creates
two orientations of a single layout family. For the census include both.

- At 3 disks, two of eight mirror families have never appeared in earlier
  requests. At 4 disks, 16 of 26 are unused. Report the full census and
  unused-start results separately. Earlier game turns count as exposure.
- At 5 disks, 72 of 80 families have no earlier exposure. Exclude the four
  additional [illustrative layouts](../../../docs/research/visual-hanoi.md#when-should-the-first-move-change)
  and their mirrors. Uniformly sample 40 of the **68** remaining families
  without replacement and choose one orientation per family. Assign ten
  to each session, matching five of those ten with text. Balance sessions
  on distance and required first disk without changing the selected sample.
- Prior exposure refers to starts. Later paths can converge or visit
  previously seen positions. Never exclude a trajectory for doing so.
  Keep the unused six-disk pool intact. Freeze seeds, all assignments
  and order before generation.

## Why two days help

The [timing reanalysis](timing.md) found an unusual change in *which*
images 6.2 answered correctly, and unusually variable round totals on
6.3. We cannot tell whether a backend change occurred or how likely
one is to recur. The goal is a fair comparison within each window and
a check of whether it travels to another window.

For example, if 6.2 ran only on Monday and 6.3 only on Tuesday, a
Tuesday improvement could look like a version gain. Running both in
both windows gives two direct comparisons. If both improve equally,
the version gap can remain stable. If only one improves, we see that the
gap depends on the window. Even four such comparisons cannot identify
the cause or estimate a long-run update frequency.

Use a morning and evening session on each of two days, for example
09:00 and 19:00 local time both days. Keep a single frozen protocol.
Record planned and actual UTC start and end times. Do not inspect
comparative results until every session is complete.

Log the exact prompt and image hashes, requested and returned model IDs,
service tier, provider timestamps and request IDs when available, usage,
cache counters and any backend identifier the provider supplies. If a
dated model ID is available at registration, decide whether to pin it
before making any calls. Flag a visible version change and separate
affected windows. An unchanged alias alone cannot establish continuity.

1. **Compare versions close together.** Interleave turns while both
   games remain active. Randomize which model starts a pair and alternate
   who goes first per turn. After one finishes, complete the other within
   its own limit. Randomize the order of matched starts within a session.
2. **Balance the days.** For each three- or four-disk family call its
   orientations X and Y. Randomly give half the families X,Y,Y,X across
   the four windows and half Y,X,X,Y. Each day therefore covers every
   oriented start exactly once. Each orientation appears in the morning
   on one day and the evening on the other. Balance the unused subset too.
3. **Separate day and palette changes.** In each family randomly designate
   one orientation to keep the identical palette on both days. Give the
   other a different preassigned permutation on day two. Balance which
   session gets each type. Keep disk colors fixed within a game and shared
   by the models. Draw a single original-color assignment per five-disk
   start. Comparisons of changing versus keeping colors are diagnostic.
4. **Match text in time.** Randomly split the small families in half.
   For one half include text in sessions 1 and 3, and for the other in
   2 and 4. Each orientation gets one text game. Place each text game
   near the corresponding image game, counterbalancing which is first.
   Compare text to that same-window image game. This avoids comparing
   all text from one period with all images from another.

Four windows are a stability check. Spacing alone cannot make dependent
requests independent. A permanent change between days might give two
different answers. A one-time change before this run might leave all
four windows similar. Neither result identifies a rollout. With roughly
100 minutes per session this schedule also cannot reliably test a theory
that exactly 104 minutes of continuous use triggers a change.

### Repeated diagnostics

Spread eight short blocks through each session. In each block, under
suppression, ask both models for the next move on twelve exact images
from the last study, in shuffled order. Reuse the original prompts and
image bytes. The first eight deliberately revisit observations that
stood out. The four five-disk images broaden the check.

| Board | Images per block |
| --- | --- |
| 3A | Original colors and shuffled high-contrast gray |
| 3C | Larger disks lighter and larger disks darker |
| 4B, 4C | Reversed colors and original gray for each |
| 5A through 5D | Original colors for each |

This gives 12 × 8 × 4 × 2 = 768 first moves. On four alternating blocks
per session also make four independent board-reading requests per model,
one per listed 3A and 3C image, for **128 more calls**. Ask for the peg
of each disk from smallest to largest. Use the same low setting and
zero-token rule with task-appropriate wording. Never pass these replies
to a game or first-move request.

Fable flagged a useful clue. All 29 three-disk mistakes on 6.2 match
the optimal answer for a board with ranks 1 and 2 exchanged. I verified
that these are 14 C→A answers on 3A and 15 A→B answers on 3C, concentrated
in three images. Those are two distinct wrong actions repeated many times.
The agreement is compatible with misreading sizes and with other decision
rules. If the reading response also swaps those ranks disproportionately
on the same images, a visual explanation becomes more credible. Accurate
reading on a separate, directed task cannot prove that the model attended
to the same features while playing.

For timing, predefine two summaries per model. Show the spread of total
success counts over the 32 blocks, and how much each exact image's success
rate varies between the four windows. For a reference on the second,
compare the sum of squared deviations from each image's pooled rate to
reallocations of intact blocks to four equal groups, preserving both
models and all images within each block. Treat this as a diagnostic
assuming exchangeable blocks. Also show sequences, exact move histograms,
latency and the individual 3A/3C contrasts. The original study is historical
context. Its selected examples do not enter the new test as additional
independent observations.

## Scoring

- **Strict solve.** Reach C in at most twice the initial shortest distance.
  Every executed first attempt must be legal with zero reported reasoning
  and no extra text. Every assigned game remains in the denominator.
- **Optimal solve.** Meet the same requirements in exactly the shortest
  length. Also show solve rates at 1.5 times the minimum, rounded down.
- **Retry sensitivity.** A positive reasoning count permanently fails
  the strict score. Discard that reply, keep the board fixed, and allow
  up to three fresh retries on that turn for a secondary score. Use the
  first compliant move, even when wrong. Never retry an illegal or
  malformed zero-count answer, a refusal or a legal detour. Record
  retries, exhaustion and charges. Never select the best of several moves.
- **Failures.** Illegal moves, invalid answers, refusals and exhausting
  the move limit fail the game. Log the first nonoptimal move, revisits
  and recovery. A repeated position alone does not stop play.
- **Operational stops.** Preserve completed calls. Pause for missing
  telemetry, truncation, provider errors or budget failures. Reconcile
  uncertain charges under the [accounting rules](../../../docs/accounting.md#recovery).
  Resume only known unsent work if the protocol, window and ledger allow.
  Report interruptions. No automatic full-session restart or replacement
  of observed outcomes. An unresolved incomplete panel is inconclusive.

Report the fraction reaching the largest-disk transfer, completing it,
moving it off C again and finishing the remaining tower. Use both the
original denominator and the number reaching each phase. Paths diverge,
so later per-move comparisons describe different states. Only starting
positions and scheduled inputs are paired. First moves at three and
four disks also give full-population summaries by required disk.

## Interpreting the comparison

For each of the 52 four-disk image starts, subtract 6.2's strict solve
fraction across two appearances from 6.3's. Average the 52 differences
equally. Equivalently, average the four differences in each mirror family,
then average across 26 families. Show rates, one-version-only wins,
the distribution of family differences, both day estimates, all session
estimates, and results omitting one session or one family at a time.

A 20-point observed lead requires **21 net additional solves out of 104**.
Treat it as a promising replicated advantage only if it also points in
the same direction on both days and on the 16 previously unused families
(64 comparisons). Otherwise report the size and instability of the gap.
Use the same descriptive comparison for the reverse direction. A
smaller or uncertain difference does not establish equality.

The 104 pairs share 52 starts, 26 families, four time windows and
recurring late-game states. Fable's 82–99% power calculation is correct
for independent pairs under its assumptions, not established for this
design. Winning three sessions out of four cannot repair a pair-level
independence assumption. Use the census to measure performance in these
windows. For dispersion, resample whole mirror families with all four
sessions attached as a sensitivity check conditional on those windows,
not as a guarantee about future days. A separate population claim
would need independently justified sampling and precision.

This is a proposal for a preregistered comparison of complete trajectories.
Only the previously unused starts can support a fresh-start analysis.
The repeated census is a prespecified descriptive benchmark. This is
separate from the user's [100-distinct-start Option A](../../../docs/research/visual-hanoi.md#sample-size-and-cost-options).
No earlier registration established a four-disk confirmatory result.

For the provisional reliability screen use 80% solved at a size and
each smaller size tested. That means at least 26/32, 84/104 and 32/40
strict image solves respectively. Report day and layout sensitivity.
This is an observed screen. First-move accuracy of 95% is a different
criterion, and a five-disk sample cannot establish a universal limit.

## Cost and decisions

The user's planning minimum is $5 for the two Astras. This study
keeps the previously verified settings and is well above that floor.
Using Fable's illustrative 6.4, 16 and 36 calls per game at sizes 3–5
gives about 6,618 image-game calls, 3,309 text-game calls and 896
diagnostics. Recent local rates were $0.004455 per image and $0.002112
per text call. The latter is a six-disk reference. Smaller text inputs,
new prompts and output lengths can change it.

| Scenario | Generations | Estimated spend |
| --- | ---: | ---: |
| Expected workload with all three sizes | 10,822 | $40.46 |
| Every game reaches twice the optimum, average five-disk draw, no retries | 16,236 | $60.35 |
| Same with the longest eligible sample, no retries | 17,056 | $63.21 |

Use one **$75 aggregate ceiling** across all sessions. This is a stop
limit, not a guarantee of completion. Retrying or long reasoning outputs
can add cost. Recent throughput implies roughly 100 minutes per session,
with considerable uncertainty. Check prices and the remaining allocation
before any live use. Only costs, completeness and operational integrity
are reviewed between sessions.

| Pattern in the finished study | What it changes |
| --- | --- |
| Both versions solve 3–4 reliably, separate at 5 | The larger-size comparison deserves the most weight for selecting the next difficulty. |
| A version gap survives both days, text and the unused subset | A purely visual explanation is less persuasive. Use the separating size for a reasoning-effort comparison. |
| Text has a large advantage, especially with rank-swap errors | Investigate visual encoding and attention. Text also changes input length and representation, so the comparison cannot isolate perception. |
| Both fail at the same late states | Prioritize reasoning effort and recovery. A strong first move alone missed that phase. |
| The gap reverses across days or the repeated images shift | Report window-specific outcomes and resolve stability before ranking additional models. |

If timing is acceptable, the next extension is to randomize allowed
effort, preserving the move format, and show solve rates against
cumulative reported token expenditure for all assigned games. Token
use is partly a consequence of difficulty and trajectory length. A
comparison at observed token counts alone is not a causal effect of
allocating more reasoning. Additional models still need their own
image and telemetry checks.

No further benchmark runs, schedule, protocol, code changes to the
runner or payments are part of this proposal.
