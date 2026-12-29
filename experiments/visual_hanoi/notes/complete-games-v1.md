# Where the Astras lost complete games

GPT-6 (Codex) with GPT-6 subagents. Run
`20261221T170000Z-visual-complete-games-v1-live-panel`, December 21–22,
2026 Pacific. The [study record](findings.md#complete-games-across-four-sessions)
contains the user's contributions, the late start and interruption in
session 2, the total scores and the evidence location. The
[protocol](../protocols/complete-games-v1.md) defines the registered
comparisons. All game counts below use strict scoring unless specified.
Each turn was a fresh request with the current board, no history and
`fable_05` at low effort. These scores measure a sequence of move
decisions. They cannot establish how much computation an answer required.

## Four-disk images

**6.3 led by 19 solves out of 104, two short of the registered threshold.**
It led on each day and on the 16 previously unused families. Each
model passed the 80% observed image reliability screen only at three
disks. The predicted one-disk gain did not occur.

| Games | 6.3 | 6.2 | Only 6.3 | Only 6.2 | Both | Neither | Gap in points |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 77/104 | 58/104 | 26 | 7 | 51 | 20 | +18.27 |
| Unused families | 44/64 | 33/64 | 17 | 6 | 27 | 14 | +17.19 |
| Monday | 40/52 | 31/52 | 14 | 5 | 26 | 7 | +17.31 |
| Tuesday | 37/52 | 27/52 | 12 | 2 | 25 | 13 | +19.23 |
| Monday AM | 21/26 | 17/26 | 7 | 3 | 14 | 2 | +15.38 |
| Monday PM | 19/26 | 14/26 | 7 | 2 | 12 | 5 | +19.23 |
| Tuesday AM | 18/26 | 11/26 | 8 | 1 | 10 | 7 | +26.92 |
| Tuesday PM | 19/26 | 16/26 | 4 | 1 | 15 | 6 | +11.54 |

The [paired counts](complete-games-v1-pairs.csv) include each start,
each family of two starts related by exchanging A and B, and every
omission. Across the 52 starts, 6.3 led on 20, tied on 26 and trailed
on six. Across 26 families those counts were 14, ten and two. Omitting
one session gave gaps of +15.38 to +20.51 points. Omitting one family
gave +16 to +22. The direction survived every omission, while clearing
20 points depended on the included cases. The central 95% of 10,000
whole-family resamples spanned +5.77 to +29.81 points. This describes
sensitivity to family weights within these four sessions. It gives no
uncertainty estimate for future sessions.

Across all 264 pairs, 6.3 alone solved 46 and 6.2 alone solved 12. Both
solved 126 and both missed 80. Four disks accounted for 31 of the 34 net
additional solves. The pooled result gives each game equal weight, with
156 four-disk pairs, 48 three-disk pairs and 60 five-disk pairs.

## The two three-disk failures

**Exploratory.** Each model solved the other's failed start. All 15
suboptimal moves among 587 executed moves in 96 games occurred at
`BCB`. The letters locate disks from smallest to largest. The goal is
to stack all three on C. With disks 1 and 3 on B and disk 2 on C,
moving disk 2 from C to A is the only shortest next move. All 15
errors moved disk 1, thirteen to C and two to A.

- In image pair `s1-b5-18`, 6.3 started at `BCB` and moved the smallest
  disk B→C then C→B six times. It exhausted 12 moves. 6.2 took six.
  Both took six on the identical image in `s4-b5-19`.
- In text pair `s1-b7-02`, 6.2 correctly went from `CCB` to `BCB`.
  It made one round trip via A and three via C. On turn ten it moved
  disk 2 to A, followed the shortest route and reached `BCC` at the
  14-move cap. One move remained. 6.3 took seven.

Counting only the first encounter per game, 6.3 erred in 2/9 and 6.2
in 3/9 at `BCB`. Both were correct in 9/9 each at the A/B counterpart
`ACA`. The other three games with detours eventually finished. These
are selected visits. Each return constitutes another opportunity to
repeat the same mistake, and the model has no history of earlier moves.

## Matched text and image games

Each text game had an adjacent image game with the same initial state
and model. The denominator in each column is the number of such pairs.
The totals include only the 88 matched image games per model.

| Astra | 3 disks, of 16 | 4 disks, of 52 | 5 disks, of 20 | All, of 88 | Text only | Image only |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6.3, text / image solves | 16 / 16 | 45 / 38 | 2 / 0 | 63 / 54 | 13 | 4 |
| 6.2, text / image solves | 15 / 16 | 33 / 30 | 0 / 0 | 48 / 46 | 6 | 4 |

The matched text gain was 10.23 points for 6.3 and 2.27 for 6.2.
At four disks, 6.3 had 11 text-only and four image-only solves. 6.2
had six and three. As a descriptive cross-check, the four-disk optimal
counts were 38 vs 29 for 6.3 and 19 vs 19 for 6.2. Text also changes
input length and how the stacks are encoded. The contrast cannot
identify a visual perception error on its own.

### Which peg held the largest disk?

**Exploratory, prompted by the three-disk traces.** Swapping A and B
while keeping target C fixed preserves the shortest solution length.
The experiment included both orientations for every four-disk family.
The table compares the same-session subset first, then all image games.

| Astra | Largest starts on | Text | Matched image | All images | Monday images | Tuesday images |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 6.3 | A | 22/26 | 23/26 | 48/52 | 24/26 | 24/26 |
| 6.3 | B | 23/26 | 15/26 | 29/52 | 16/26 | 13/26 |
| 6.2 | A | 17/26 | 17/26 | 33/52 | 17/26 | 16/26 |
| 6.2 | B | 16/26 | 13/26 | 25/52 | 14/26 | 11/26 |

The seven extra four-disk 6.3 text solves split into eight more with the largest
on B and one fewer with it on A. Among all 52 same-day pairs of
A/B counterparts in images, 6.3 solved only the A orientation 20
times and only B once. The corresponding counts for 6.2 were 11
and three. The images differ in peg labels, screen positions, stacks
and potentially colors. Repeated paths also share decisions. The
data leave open whether the difference follows a label, its location
or a particular arrangement of disks.

For the registered palette comparison, each four-disk subset comprised
26 starts on both days. With the same colors, day two vs day one gave
18 vs 19 solves for 6.3 and 14 vs 16 for 6.2. With changed colors it
gave 19 vs 21 and 13 vs 15. At three disks the only change was 6.3
going from 7/8 to 8/8 with the same colors. These small net changes
can mask individual reversals.

## Where play broke down

For all 338 games that reached a position where the largest disk could
move directly to C, the model made that move immediately. Neither
version ever moved it off C afterward. At four disks 6.3 reached this
point in 126/156 games and 6.2 in 96/156. They then finished 122/126
and 91/96. Thus 30 of the 31 net additional solves correspond to a
difference in reaching that position. At five disks both preparation
and the remaining four-disk tower were difficult. The later phases
contain only games that survived the earlier ones.

Each cell with two counts below lists **6.3 / 6.2**. “Ready” and
“placed” have identical counts. The 1.5× column rounds the move allowance
down and includes optimal solves. The failure columns use the first
stopping reason. One additional five-disk 6.2 text game ended on format.

| Input | Disks | Each | Ready | Solved | Within 1.5× | Illegal | Move cap | Reasoning |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Image | 3 | 32 | 31 / 32 | 31 / 32 | 30 / 32 | 0 / 0 | 1 / 0 | 0 / 0 |
| Image | 4 | 104 | 81 / 63 | 77 / 58 | 73 / 54 | 12 / 20 | 15 / 26 | 0 / 0 |
| Image | 5 | 40 | 9 / 6 | 1 / 0 | 0 / 0 | 26 / 22 | 13 / 18 | 0 / 0 |
| Text | 3 | 16 | 16 / 16 | 16 / 15 | 16 / 14 | 0 / 0 | 0 / 1 | 0 / 0 |
| Text | 4 | 52 | 45 / 33 | 45 / 33 | 44 / 30 | 5 / 2 | 0 / 17 | 2 / 0 |
| Text | 5 | 20 | 4 / 2 | 2 / 0 | 1 / 0 | 7 / 11 | 4 / 8 | 7 / 0 |

**First moves.** The columns give optimal first moves out of games
requiring each disk, pooling representations and keeping invalid
attempts in the denominator. Small counts for the largest disks
limit comparisons.

| Astra | Disks | Disk 1 | Disk 2 | Disk 3 | Disk 4 | Disk 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6.3 | 3 | 30/30 | 11/12 | 6/6 | — | — |
| 6.2 | 3 | 30/30 | 11/12 | 6/6 | — | — |
| 6.3 | 4 | 88/102 | 27/36 | 10/12 | 6/6 | — |
| 6.2 | 4 | 72/102 | 22/36 | 5/12 | 6/6 | — |
| 6.3 | 5 | 21/36 | 4/14 | 1/5 | 3/3 | 2/2 |
| 6.2 | 5 | 20/36 | 4/14 | 0/5 | 1/3 | 2/2 |

**Recovery.** A detour is a legal move that fails to shorten the
remaining path. The three counts show the turn of the first detour.
A revisit means any repeated position within that game.

| Astra | Disks | Turn 1 / 2 / later | Revisited | Solved after a detour |
| --- | ---: | ---: | ---: | ---: |
| 6.3 | 3 | 1 / 1 / 0 | 2/48 | 1/2 |
| 6.2 | 3 | 1 / 2 / 0 | 3/48 | 2/3 |
| 6.3 | 4 | 22 / 23 / 18 | 52/156 | 33/63 |
| 6.2 | 4 | 49 / 21 / 26 | 86/156 | 33/96 |
| 6.3 | 5 | 27 / 15 / 14 | 48/60 | 3/56 |
| 6.2 | 5 | 33 / 17 / 9 | 54/60 | 0/59 |

### Immediate reversals

Exploratory recount on December 28 after the user raised “thrashing”.
In each [strict path](complete-games-v1-scores.csv), count adjacent
executed moves that return to the position two moves earlier. For
example, `BC CB BC` has two reversals in two opportunities. The count
includes all disk ranks. An attempted illegal move ends the path.

| Astra | Games with a reversal | Games with at least two moves | Reversals / opportunities |
| --- | ---: | ---: | ---: |
| 6.3 | 98/264 | 252/264 | 994/3,633 |
| 6.2 | 143/264 | 259/264 | 1,837/4,733 |

There was a reversal in 102/103 games that hit the move limit and
61/310 that finished successfully. Longer paths offer more chances
to reverse a move. Overlapping pairs are dependent. Early failures
can reduce observed reversals even if play gets worse.

An exploratory recount on December 29 distinguished immediate undos
from two consecutive round trips, such as `BC CB BC CB`. At least one
such cycle appeared in 106/264 games for 6.2 and 62/264 for 6.3.
They appeared in 99/103 games that hit the move cap and 21/310 games
that finished successfully. Across both models, 1,162 of 2,831 individual
undos reduced the shortest remaining distance. This motivated the
[move-history question](findings.md#move-history-in-turn-by-turn-play).

## Timing and perception checks

**The Monday morning game total.** 6.2 solved 39, 32, 33 and 34 of
66 games in session order. The four-disk text subtotals were 11, 6,
10 and 6 of 13, on different starts. Monday morning and Tuesday
evening shared the same 26 four-disk image starts. 6.2 solved 13 in
both, four only Monday, three only Tuesday and six in neither. Half
repeated the palette. A Monday morning advantage was a post hoc
observation on one morning with a particular mix of boards.

**The registered timing check** asked whether each of 12 fixed
images received more similar outcomes within sessions than expected
when shuffling 32 intact blocks. This preserves changes shared by
images in a block. It assumes blocks are interchangeable across sessions
under the reference model. It is sensitive to different images changing
in opposite directions. The [check sequences](complete-games-v1-checks.csv)
include eight move replies per image per session, in block order.

| Session (Pacific) | First to last call (UTC) | 6.3 block totals of 12 | 6.2 block totals of 12 | 6.3 / 6.2 of 96 |
| --- | --- | --- | --- | ---: |
| Mon AM | Dec 21 17:05–18:45 | 8 10 9 10 7 9 10 10 | 7 7 7 7 8 7 7 8 | 73 / 58 |
| Mon PM | Dec 22 04:14–07:02 | 9 10 8 7 9 11 8 10 | 9 7 8 9 8 6 5 5 | 72 / 57 |
| Tue AM | Dec 22 17:00–19:08 | 10 8 9 9 8 10 10 10 | 8 6 6 7 8 10 7 8 | 74 / 60 |
| Tue PM | Dec 23 03:00–05:05 | 11 9 11 9 10 10 9 9 | 9 10 10 8 8 8 8 8 | 78 / 69 |

| Astra | Block range | Sample variance | Sum of squared deviations | Shuffles at least as large | Diagnostic p |
| --- | ---: | ---: | ---: | ---: | ---: |
| 6.3 | 7–11 | 1.112 | 0.27734 | 7,632/10,000 | 0.7632 |
| 6.2 | 5–10 | 1.597 | 1.29688 | 13/10,000 | 0.0014 |

The 6.2 first-move results clustered by session. For example, on 4B
with reversed colors it scored 5, 2, 2 and 8 of eight. On 4C with
original gray it scored 0, 5, 4 and 5. This is evidence that the
[earlier timing concern](timing.md) matters for some repeated images.
The test does not specify a breakpoint, estimate a time-of-day effect
on complete games or identify a service change. The analogous 6.3
check showed little evidence of clustering here. Even a stable model
can be sensitive to a particular rendering. On 4B, 6.3 scored 29/32
with reversed colors and 3/32 with original gray.

All 768 move checks had 521 input tokens, seven output tokens and
zero cached or reported reasoning tokens. Across all 10,158 replies,
returned names matched the requested aliases, service tier was
`default`, request IDs were present and no system fingerprint was
reported. The session 2 interruption occurred in block 5.

| Session | Input tokens | Output tokens | Reported reasoning tokens |
| --- | ---: | ---: | ---: |
| Monday AM | 1,016,154 | 16,367 | 129 |
| Monday PM | 1,069,541 | 17,662 | 45 |
| Tuesday AM | 1,164,105 | 18,922 | 52 |
| Tuesday PM | 1,073,755 | 18,493 | 261 |

**Independent readings.** Each model correctly reported disk locations
on 64/64 separate readings across four three-disk images. On those
images 6.2 chose the optimal move 108/128 times. Eighteen of its 20
errors matched the move implied by swapping the two smallest disks.
6.3 scored 127/128, with zero swap matches. Thus the errors in action
selection can coexist with correct explicit readings. Separate requests
cannot reveal what a model perceived while choosing a move.

## Reasoning and charges

All 352 image games and 167 of 176 text games had zero reported
reasoning throughout. The nine exceptions were two 6.3 four-disk
text games and seven 6.3 five-disk text games. Replacing positive
attempts as specified gave 47/52 solves and 39/52 optimal solves on
four-disk text for 6.3, two and one more respectively. The seven
five-disk games still failed, four on the move cap and three on
illegal moves. No other cell changed.

The strict game paths cost $32.988344 through their stopping turns.
Continuing after the first positive count added $0.554880, including
$0.044944 for 21 immediate retry calls and $0.509936 for subsequent
turns. Move and reading checks cost $3.416064 and $0.486912. The
reconciled provider rejection was a separate $0 event.

## Inspect the evidence

The [scores](complete-games-v1-scores.csv) give the strict path as
executed peg pairs, for example `BC CB` for B→C then C→B. An unplayed
stopping reply is separate. In the checks, a move has two letters
and a reading three. Reading sequences use even blocks only. The
[solver](../../../src/visual_hanoi/board.py) defines the transition
and distance functions. With local evidence, pass the `pairs` array
from `manifest.json` and the list in `games.json` to
[`analyze`](../../../src/visual_hanoi/game_analysis.py) and compare
with `game-analysis.json`. The replay matched, including the two
seeded resampling calculations. The CSVs preserve the counts and
strict paths for review without the local raw files.
