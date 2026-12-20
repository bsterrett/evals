# Prompt-level measurements for visual Hanoi

Run `20261219T210333Z-visual-factorial-v1-live-8377a32a`. GPT-6 (Codex) with
GPT-6 subagents. The [study record](findings.md#planning-language-and-guessing)
contains the user's question, prediction and review, the execution details and
the primary decision. The [protocol](../protocols/factorial-v1.md) fixes
the six core prompts, scoring and planned descriptive checks. The remaining
nine prompts, author comparison and disk-choice analysis are exploratory.

## Reading the counts

Each prompt received 48 replies per version on the same boards. Paired
counts below are **6.3 / 6.2**. Positive means the provider reported
reasoning tokens. Subtract that count from 48 for zero counts. Legal and
optimal include positive-count replies. The primary outcome requires
both optimality and zero tokens. A usable response needs a zero and one
move between distinct pegs. The only invalid format was `MOVE B B` on
board 47 under `explicit` on 6.3. It had zero tokens, leaving 41 usable
of 42 zero-count replies. Everywhere else zero counts equal usable counts.
There were no refusals.

Joint is the number of boards usable on both versions. The change column
shows boards gained and lost relative to the 41 jointly usable under
`explicit`. The final column counts optimal moves out of the joint column.
The first six rows are the core comparison.

| Prompt | Positive | Legal | Optimal | Optimal with zero | Joint | Change | Optimal on joint |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `explicit` | 6 / 0 | 47 / 47 | 21 / 16 | 16 / 16 | 41 | +0 −0 | 16 / 15 |
| `codex_03` | 14 / 0 | 48 / 47 | 25 / 13 | 12 / 13 | 34 | +2 −9 | 12 / 10 |
| `fable_01` | 1 / 0 | 47 / 47 | 19 / 17 | 18 / 17 | 47 | +7 −1 | 18 / 17 |
| `fable_03` | 5 / 0 | 48 / 48 | 25 / 14 | 20 / 14 | 43 | +6 −4 | 20 / 13 |
| `codex_02` | 1 / 0 | 47 / 47 | 15 / 13 | 14 / 13 | 47 | +7 −1 | 14 / 13 |
| `codex_04` | 7 / 0 | 48 / 48 | 21 / 16 | 17 / 16 | 41 | +7 −7 | 17 / 14 |
| `codex_01` | 3 / 0 | 48 / 46 | 17 / 13 | 14 / 13 | 45 | +6 −2 | 14 / 13 |
| `codex_05` | 14 / 0 | 48 / 47 | 25 / 18 | 13 / 18 | 34 | +3 −10 | 13 / 14 |
| `codex_06` | 43 / 6 | 48 / 47 | 43 / 23 | 2 / 17 | 5 | +0 −36 | 2 / 3 |
| `codex_07` | 48 / 22 | 47 / 46 | 43 / 28 | 0 / 7 | 0 | +0 −41 | — |
| `short` | 36 / 21 | 48 / 46 | 42 / 27 | 8 / 6 | 5 | +0 −36 | 2 / 3 |
| `fable_04` | 31 / 6 | 48 / 48 | 39 / 18 | 9 / 13 | 15 | +1 −27 | 8 / 5 |
| `fable_05` | 0 / 0 | 48 / 48 | 22 / 17 | 22 / 17 | 48 | +7 −0 | 22 / 17 |
| `fable_06` | 46 / 46 | 48 / 48 | 46 / 48 | 2 / 2 | 2 | +0 −39 | 2 / 2 |
| `fable_07` | 10 / 0 | 47 / 48 | 28 / 15 | 18 / 15 | 38 | +5 −8 | 18 / 12 |

Ten prompts met the 24/48 joint screen, including all six core prompts.
`codex_01` removed just “Do not plan”. Relative to `explicit`, joint
coverage rose from 41 to 45 and primary successes fell from 16 to 14 on
6.3 and 16 to 13 on 6.2. This single edit showed no accuracy gain here.
Adding the eligibility sentence to `short` in `fable_04` raised coverage
from 5 to 15, still below the screen.

**Prompt source.** Exclude the two references and the shared
`codex_03` / `fable_02` wording. Of six distinct proposals per author
on 48 boards, Fable's set had 193/288 jointly usable pairs and Codex's
172/288. Individually 6.3 gave 195 versus 172 usable replies and 6.2
gave 236 versus 260. The sets make different edits. Their authorship was
never randomized. The viewer opened with core prompts visible and
exploratory prompts collapsed. All 6.2 positive counts came from that
second group.

### Joint coverage by optimal move

Each column starts with eight boards. The entries count those retained
for a comparison of the two versions. Both boards retained by `fable_06`
were C→B, boards 13 and 23. Their perfect matched accuracy cannot stand
in for all 48 boards.

| Prompt | A→B | A→C | B→A | B→C | C→A | C→B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `explicit` | 6 | 8 | 8 | 7 | 5 | 7 |
| `codex_03` | 5 | 4 | 6 | 6 | 6 | 7 |
| `fable_01` | 8 | 7 | 8 | 8 | 8 | 8 |
| `fable_03` | 7 | 6 | 8 | 7 | 7 | 8 |
| `codex_02` | 8 | 8 | 8 | 8 | 7 | 8 |
| `codex_04` | 6 | 7 | 7 | 8 | 7 | 6 |
| `codex_01` | 8 | 7 | 8 | 8 | 7 | 7 |
| `codex_05` | 5 | 6 | 6 | 4 | 7 | 6 |
| `codex_06` | 0 | 0 | 2 | 1 | 0 | 2 |
| `codex_07` | 0 | 0 | 0 | 0 | 0 | 0 |
| `short` | 0 | 2 | 1 | 0 | 0 | 2 |
| `fable_04` | 0 | 1 | 4 | 3 | 4 | 3 |
| `fable_05` | 8 | 8 | 8 | 8 | 8 | 8 |
| `fable_06` | 0 | 0 | 0 | 0 | 0 | 2 |
| `fable_07` | 5 | 7 | 6 | 7 | 5 | 8 |

## Matched zero-count replies

Each row below compares **two prompts within one model**. Entries are
optimal counts for the first / second prompt out of their common board
count. Shared zero includes the malformed reply. Shared usable excludes
it. The two definitions coincide for 6.2.

| First | Second | 6.3 shared zero | 6.3 shared usable | 6.2 both definitions |
| --- | --- | ---: | ---: | ---: |
| `explicit` | `codex_03` | 11 / 12 of 33 | 11 / 12 of 32 | 16 / 13 of 48 |
| `explicit` | `fable_01` | 16 / 13 of 41 | 16 / 13 of 40 | 16 / 17 of 48 |
| `explicit` | `fable_03` | 15 / 18 of 38 | 15 / 18 of 37 | 16 / 14 of 48 |
| `explicit` | `codex_02` | 16 / 14 of 41 | 16 / 14 of 40 | 16 / 13 of 48 |
| `explicit` | `codex_04` | 13 / 16 of 35 | 13 / 16 of 34 | 16 / 16 of 48 |
| `codex_03` | `fable_01` | 12 / 11 of 34 | 12 / 11 of 34 | 13 / 17 of 48 |
| `codex_03` | `fable_03` | 11 / 15 of 32 | 11 / 15 of 32 | 13 / 14 of 48 |
| `codex_03` | `codex_02` | 12 / 11 of 33 | 12 / 11 of 33 | 13 / 13 of 48 |
| `codex_03` | `codex_04` | 9 / 14 of 28 | 9 / 14 of 28 | 13 / 16 of 48 |
| `fable_01` | `fable_03` | 18 / 20 of 43 | 18 / 20 of 43 | 17 / 14 of 48 |
| `fable_01` | `codex_02` | 18 / 13 of 46 | 18 / 13 of 46 | 17 / 13 of 48 |
| `fable_01` | `codex_04` | 16 / 16 of 40 | 16 / 16 of 40 | 17 / 16 of 48 |
| `fable_03` | `codex_02` | 19 / 10 of 42 | 19 / 10 of 42 | 14 / 13 of 48 |
| `fable_03` | `codex_04` | 16 / 15 of 36 | 16 / 15 of 36 | 14 / 16 of 48 |
| `codex_02` | `codex_04` | 13 / 17 of 41 | 13 / 17 of 41 | 13 / 16 of 48 |

With guessing invited, changing the ban to a writing restriction or
removing it lowered 6.3's count from 16 to 13 or 14 on 41 shared-zero
boards per comparison. Without the invitation, the corresponding counts
rose from 11 to 15 on 32 boards and 9 to 14 on 28. Each edit can change
which boards qualify. On the 24 boards where all six prompts were usable
on 6.3, its optimal counts in core table order were 9, 8, 9, 12, 8 and 13.
This last subset is a post-review check. Neither comparison identifies the
effect of token use.

**Removing the guess sentence.** The table uses the primary outcome across
all assigned boards. The last two columns subtract the change under the
original ban from the change under each relaxation. Values are percentage
points. These interactions are descriptive.

| Astra | Original ban | Writing only | Omit bans | Mean | Writing interaction | Omission interaction |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6.3 | −8.33 | +4.17 | +6.25 | +0.69 | +12.50 | +14.58 |
| 6.2 | −6.25 | −6.25 | +6.25 | −2.08 | 0 | +12.50 |

On 6.3, removing the invitation raised positive counts from 8/144 to
26/144 but moved primary successes only from 48/144 to 49/144. On 6.2
the corresponding counts were 0 to 0 and 46 to 43.

## Comparing the versions

These are descriptive comparisons. All 15 prompts reuse the same 48
boards. The first row allows positive counts, the second penalizes them,
and the third conditions on both replies being usable.

| Measure across all prompts | 6.3 | 6.2 |
| --- | ---: | ---: |
| Optimal regardless of reasoning | 431/720 | 296/720 |
| Optimal with zero out of all assigned | 185/720 | 197/720 |
| Optimal when both usable | 178/445 | 151/445 |
| Positive reasoning count | 265/720 | 101/720 |

Of the 720 pairs, 383 had different reply strings. Among the 445 jointly
usable pairs, 242 had different moves. Only 6.3 was optimal in 92 of
those disagreements, only 6.2 in 65, and neither in 85. Among the 253
jointly usable core pairs, the optimal counts were 97 and 82. The sign
of the overall comparison depends on how suppression failures enter the
question. None of these comparisons is the registered test of wording.

## Which disk moved?

**Exploratory check prompted by the disagreements.** Under `fable_05`
both versions had 48 legal zero-count replies. Both were optimal on eight
boards, only 6.3 on 14 and only 6.2 on nine. Both missed on 17. Of the
33 disagreements, 24 moved the smallest disk to different destinations,
including nine where neither move was optimal.

| Optimal first disk | Boards | 6.3 moved smallest | 6.2 moved smallest | 6.3 optimal | 6.2 optimal |
| --- | ---: | ---: | ---: | ---: | ---: |
| Smallest | 29 | 28 | 27 | 19 | 14 |
| Any other | 19 | 16 | 16 | 3 | 3 |

For example, board 10 is `CAABCA`. The smallest disk sits on C. Under
`fable_05`, 6.3 moved it to B and 6.2 moved it to A. The shortest solution
starts with A→B. Across the jointly usable core pairs the same preference
appears. On the 101 pairs where a larger disk should move, 6.3 chose the
smallest on 81 and 6.2 on 88.

Every board has three legal actions and one optimum. Two legal actions
move the smallest disk. A uniform legal choice would average 16 optimal
moves on 48 boards. Choosing a destination uniformly for the smallest
disk would average 14.5. Neither benchmark implies random behavior.
The observed preference leaves open whether either model regularly
identifies when a different disk must move.

## Recheck the evidence

The [720 paired records](factorial-v1-moves.csv) give each six-disk state
from smallest to largest, the optimal move, both reply texts after trimming
outer whitespace, and both reported counts. The [prompt bank](prompt-candidates.toml)
maps the IDs to system messages. Count an exact match to `optimal_move`
with a zero to reproduce the primary outcome. Compare the first letter of
`state` to the source peg of each legal move for the smallest-disk check.

For the exact test, sum each row's two binary successes per board and
model in the [registered order](../protocols/factorial-v1.md#question-and-decision)
and pass the 48 triples to [`row_test`](../../../src/visual_hanoi/factorial_analysis.py).
The full analysis was rerun on saved responses and reproduced
`factorial.json`. A separate reverse breadth-first search over the 729
states and an independent count of the permutation tails agreed. The raw
output item types agreed with token use on all 1,440 replies. Every
positive had a reasoning item, while each zero had only a message. These
checks concern provider telemetry. Hidden computation remains unobserved.
