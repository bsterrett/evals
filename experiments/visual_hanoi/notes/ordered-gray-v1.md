# First moves across sizes and brightness schemes

Run `20261220T195949Z-visual-ordered-gray-v1-live-4ef2c080`, 2026-12-20.
GPT-6 (Codex) with GPT-6 subagents. The [study record](findings.md#grayscale-and-brightness-order)
contains the user's predictions, thresholds, observations, execution details
and raw evidence location. The [protocol](../protocols/ordered-gray-v1.md)
defines two statistical decisions on the fixed panel. The other comparisons
are descriptive. The question about solution length arose during review.

**Reading the results.** A success is the unique optimal first move with
zero reported reasoning tokens, out of all assigned attempts. For each
model, each of 20 positions appeared in eight unnumbered camera views,
16 times per view. The [move table](ordered-gray-v1-moves.csv) contains all
5,120 replies by image, model and round. Each pair of numbers separated by
a slash in the tables below refers to **6.3 / 6.2** unless a denominator
is specified.

## Palette tests

### Removing hue

Both versions passed the test that the average gain from grayscale was
**less than 20 percentage points**. The reference comprises two matched
color schemes. Each gray palette uses the same base brightness assignment
as its color counterpart. Alternate hues and the three high-contrast
conditions do not enter this contrast.

| Astra | Gray successes of 640 | Color successes of 640 | Gray minus color | One-sided p bound |
| --- | ---: | ---: | ---: | ---: |
| 6.3 | 383 (59.84%) | 397 (62.03%) | −2.19 points | 6.92 × 10⁻¹⁶ |
| 6.2 | 350 (54.69%) | 385 (60.16%) | −5.47 points | 2.51 × 10⁻²⁰ |

The observed differences in count were −14 and −35, each below the
registered cutoff of +93. These small p bounds test a **large positive**
gain. They do not test for harm, exact equality, or a benefit on every
board. For example, on 6.3 at five disks the matched counts were 96 gray
and 84 color out of 128 each, while at four disks they were 108 and 125.
The earlier [four-layout grayscale improvement](findings.md#what-changed-with-palette-and-disk-count)
did not carry over to the matched average on this panel.

| Assignment, each out of 320 per version | 6.3 gray | 6.3 color | 6.2 gray | 6.2 color |
| --- | ---: | ---: | ---: | ---: |
| Original | 186 | 192 | 178 | 201 |
| Reversed | 197 | 205 | 172 | 184 |

The alternate color check scored 175/320 on 6.3 and 179/320 on 6.2.

### Ordering brightness by size

**The joint prediction failed.** The test required each ordered condition
to beat the shuffled high-contrast control and the two ordered rates to
be within 10 points on each model. Each entry below uses 320 replies.

| Astra | Shuffled | Larger lighter | Larger darker | Lighter minus darker |
| --- | ---: | ---: | ---: | ---: |
| 6.3 | 191 (59.69%) | 215 (67.19%) | 173 (54.06%) | +13.13 points |
| 6.2 | 169 (52.81%) | 174 (54.38%) | 176 (55.00%) | −0.63 points |

Each superiority test required at least 26 extra successes. Similarity
required a gap of at most six successes to rule out a true difference
of 10 points in either direction. The table lists the conservative
one-sided p bounds for the four required components. The cutoff was
0.025. A bound of 1 is the test's fallback near or beyond the null
boundary.

| Astra | Lighter beats shuffle | Darker beats shuffle | Lighter − darker <10 points | Darker − lighter <10 points |
| --- | ---: | ---: | ---: | ---: |
| 6.3 | 0.03155 | 1 | 1 | 2.92 × 10⁻⁹ |
| 6.2 | 0.36103 | 0.30369 | 0.00396 | 0.00966 |

For 6.3 the lighter condition gained 24 and the darker lost 18 versus
shuffled. The observed 42-move difference between directions exceeded
the user's margin. Failure of similarity alone cannot prove a true gap
above 10 points. Boards 4C and 6B contributed 12 and 11 of those 42
net moves. On 6.2 the gains of five and seven moves were small. The
directional averages met the similarity criterion even though individual
boards differed sharply, especially [3C](#three-disk-errors-and-solution-length).
Individual tests have no separate confirmatory status.

## Reliability by disk count

The standard five comprise the three color schemes and original and
reversed grayscale. They determine the 95% screen of 304 successes out
of 320 per size and model. The all-eight check adds the three high-contrast
schemes and requires 487 out of 512. Both are observed screens. Each
size contains only four layouts.

| Disks | Standard five, of 320 | All eight, of 512 | Perfect images, standard of 20 | Perfect images, all of 32 |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 320 / 313 | 508 / 483 | 20 / 19 | 31 / 29 |
| 4 | 278 / 235 | 448 / 367 | 13 / 9 | 20 / 15 |
| 5 | 215 / 191 | 354 / 300 | 5 / 7 | 11 / 12 |
| 6 | 75 / 88 | 124 / 140 | 0 / 0 | 0 / 0 |
| 7 | 67 / 87 | 100 / 143 | 0 / 0 | 0 / 0 |

Only three disks passed the standard screen. On 6.2, adding the
high-contrast conditions brought the rate down from 97.81% to 94.34%.
On 6.3 it changed from 100% to 99.22%. Only 6.3 was fully consistent
on every standard image at that size. Over all eight schemes, neither
version was fully consistent at any size.

Across all eight schemes 6.3 led 1,534 to 1,433 successes out of 2,560
per version. Its advantage at sizes three through five reversed at six
and seven. It led on nine layouts, trailed on eight and tied on three.
The model ranking depends on which positions receive weight. There
were no complete games or tests of a general version advantage here.

### Standard scores on the four layouts per size

Each entry is the number of zero-count optimal moves out of 80 per
model. A board needs 76 to reach 95%. A and B require disk 1 and C and
D require disk 2. The [case list](../data/ordered-gray-v1.toml) gives
the actual layouts. Board letters have meaning only within a size.

| Disks | A | B | C | D |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 80 / 73 | 80 / 80 | 80 / 80 | 80 / 80 |
| 4 | 80 / 80 | 50 / 28 | 68 / 48 | 80 / 79 |
| 5 | 74 / 77 | 62 / 78 | 46 / 12 | 33 / 24 |
| 6 | 30 / 22 | 37 / 48 | 6 / 13 | 2 / 5 |
| 7 | 30 / 31 | 23 / 41 | 7 / 12 | 7 / 3 |

### Three-disk errors and solution length

Every three-disk reply reported zero. Across all eight palettes,
**four of the 64 model–image combinations account for all 33 errors**.

| Board | Minimum moves | Optimal first move | 6.3 out of 128 | 6.2 out of 128 |
| --- | ---: | --- | ---: | ---: |
| 3A | 7 | A→B | 128 | 114 |
| 3B | 7 | C→A | 128 | 128 |
| 3C | 6 | C→B | 124 | 113 |
| 3D | 6 | B→A | 128 | 128 |

- On 3A, 6.2 made seven illegal C→A attempts each on original colors
  and shuffled gray. That move would put disk 2 onto disk 1.
- On 3C, 6.3 made four legal detours on shuffled gray. On the same
  board, 6.2 chose A→B in 15 of 16 trials with larger disks lighter.
  It chose the optimum in all 16 trials with the brightness reversed.
  Its other six palettes were also perfect on 3C.

**Exploratory length check.** Across all eight palettes and both models,
the six-move starts scored 493/512 (96.29%) and the seven-move starts
498/512 (97.27%). The correlation between shortest length and pooled
accuracy using the four board averages was +0.15. With only the standard
five, the rates were 320/320 and 313/320, reversing the sign. There are
only two layouts per length, and every seven-move case requires disk 1
while both six-move cases require disk 2. These data cannot isolate
distance from layout, required disk or palette. Repetitions provide no
additional distinct lengths.

## Repeat disagreement

For each exact image and model, compare the 120 unordered pairs among
16 valid replies. The rate is the fraction choosing different moves.
Report a second rate after restricting to pairs where both counts were
zero. Comparisons share replies and are descriptive.

| Disks | Standard five, all replies | All eight, all replies | All eight, both zero |
| ---: | ---: | ---: | ---: |
| 3 | 0.0% / 2.6% | 1.3% / 3.7% | 1.3% / 3.7% |
| 4 | 11.3% / 28.1% | 11.3% / 27.4% | 11.3% / 27.4% |
| 5 | 34.5% / 33.7% | 28.7% / 32.6% | 28.6% / 32.6% |
| 6 | 52.3% / 58.0% | 52.5% / 59.5% | 51.8% / 59.5% |
| 7 | 57.8% / 55.4% | 56.8% / 56.0% | 55.7% / 56.0% |

At three disks, shuffled gray gave 114 disagreements out of 960 pairs
pooled over models (11.88%), original colors 63 (6.56%), and lighter
large disks 15 (1.56%). All five others had none. For 6.2 alone,
shuffled and original colors tied. Across all sizes shuffled gray
also ranked highest pooled (1,725/4,800, 35.94%), narrowly above
alternate hues (1,691/4,800, 35.23%). For 6.3 alone alternate hues
ranked highest. These are descriptive rankings.

Low variation can accompany a mistake. On 5D with larger disks darker,
6.3 chose the same legal detour A→C on all 16 attempts. The optimum
was B→C. This was the only completely consistent image on either model
that was not perfect.

## Disk choice and suppression

The fractions in this table count disk-1 moves among **legal zero-count
replies**, using all eight palettes. The left pair of columns measures
overuse directly. A model can pick the right disk and the wrong
destination, so these counts are distinct from success rates.

| Disks | Should stay, 6.3 | Should stay, 6.2 | Should move, 6.3 | Should move, 6.2 |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 4/256 | 15/256 | 256/256 | 242/242 |
| 4 | 26/256 | 62/256 | 255/256 | 226/256 |
| 5 | 126/255 | 198/248 | 249/251 | 253/253 |
| 6 | 224/245 | 202/231 | 230/254 | 214/250 |
| 7 | 226/246 | 225/254 | 196/248 | 226/255 |

On the standard schemes alone the overuse rates at three disks were
0/160 for each model. At seven disks they were 138/152 and 143/158.
At five disks the versions diverged on these cases (80/159 and 120/156).
At six and seven both frequently moved disk 1 even when disk 2 was
required. The layouts and solution lengths change with size. This
pattern cannot by itself identify a guessing algorithm.

Including replies with positive counts, 6.3 moved disk 1 on 1,799 of
2,545 legal moves, compared with 1,792 of 2,523 legal zero-count moves.
On 6.2 both counts were 1,863 of 2,501. The preference on harder boards
persists with either denominator.

**5,098/5,120 replies reported zero reasoning tokens (99.57%).** All 22
positive counts were on 6.3, with one at five disks, eight at six and 13
at seven. All 22 moves were optimal. Allowing them in the numerator
would raise 6.3 to 1,556/2,560. The 6.2 score would remain 1,433/2,560.
There were 15 and 59 illegal moves respectively, no refusals and no
invalid formats. Neither a zero nor a positive count reveals the
amount or causal role of internal computation.

## Verification and limits

The [saved-input analysis](../../../src/visual_hanoi/ordered_analysis.py)
reproduced `ordered-gray.json`. A separate reverse breadth-first search
and raw-message check agreed on the moves and 320 image-level summaries.
An independent binomial calculation agreed on both statistical decisions.
The request and returned aliases matched throughout. All 5,120 response
IDs were distinct and no input-cache reads were reported. Every positive
count coincided with a reasoning item. Every zero contained only a
message. The service returned no backend fingerprint.

**Exploratory dependence check.** On 3A shuffled gray, 6.2 gave nine
consecutive optimal A→B replies, then seven consecutive illegal C→A
replies. Across images, successive rounds disagreed 34.25% of the
time on 6.2 versus 35.84% across all pairs. On 6.3 the corresponding
rates were 30.54% and 30.13%. The matched gray-minus-color differences
remained negative in both halves of the run (6.3, −13 then −1, and
6.2, −20 then −15, each out of 320 per arm). These checks cannot establish
independence. Temporal clustering, dependence between calls or an
unreported model change could affect the statistical guarantees.
The decisions are conditional on the [registered assumptions](../protocols/ordered-gray-v1.md#statistical-decisions).

An [exploratory reanalysis of the timing](timing.md) found additional
evidence against pooling all repetitions as independent, interchangeable
draws. It distinguishes changes on particular 6.2 images from round-wide
variation on 6.3. This limits confidence in the formal error guarantees.
The observed counts and registered decision rules above are unchanged.

**Recheck without new requests.** The [compact data](ordered-gray-v1-moves.csv)
contain one row per model, board and palette. Columns r01 through r16
give the moves in round order. AB means `MOVE A B`. A parenthesized number
is a positive reasoning count, absent for zero. Compare the letters with
`optimal_move` and exclude positive counts from the success numerator only.
The first character of `state` gives disk 1's peg. Check legality using
the [board code](../../../src/visual_hanoi/board.py). Sum the successes by
palette for each version and pass those eight totals to `comparisons` in
the registered analysis. The [run record](findings.md#grayscale-and-brightness-order)
locates the local images, raw replies and exact prompts.
