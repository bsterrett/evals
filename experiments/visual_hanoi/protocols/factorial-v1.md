# Does prohibiting planning cost optimal first moves?

Prospective protocol `visual-factorial-v1`, 2026-12-19. GPT-6 (Codex) with
GPT-6 subagents. The [user's prediction and rationale](../notes/findings.md#planning-language-and-guessing)
precede this test. The earlier calibration changed the zero-token rule
and guessing sentence together and retained the same planning ban.

## Question and decision

The prediction is that both Astra versions will choose better moves when
the system instruction relaxes its ban on planning, verification and
reconsideration, even when the provider reports zero reasoning tokens.
We can randomize the instruction. We cannot assign a reported token count.
Separate the practical outcome from the check on replies with matching counts.

**Primary outcome.** For each model, count an optimal first move with zero
reported reasoning tokens as one success. Keep every assigned request in
the denominator. Compare the six [core prompts](../README.md#review-of-the-prompt-candidates)
in three rows, each with the guessing sentence present and absent.

| Instruction | Guess invited | Guess omitted | Requests per model |
| --- | --- | --- | ---: |
| Prohibit all three activities | `explicit` | `codex_03` | 96 |
| Prohibit writing them out | `fable_01` | `fable_03` | 96 |
| Omit those prohibitions | `codex_02` | `codex_04` | 96 |

The primary gain is the success rate over the **192 relaxed requests**
minus the rate over the **96 original-ban requests**. Weight the two
relaxations equally and average over guessing. This tests the shared
prediction without picking the better wording after seeing the answers.
Averaging can hide opposite effects, so always show the two changes
separately too. All six prompts retain immediate recall, the scratch-space
restriction and the explicit zero-token rule.

- Require a positive gain and a one-sided randomization p-value at most
  0.05 on **each** version for evidence on both. A zero or opposing gain
  on either weakens the prediction. Failure to pass can also reflect noise.
- Separately flag a practically meaningful result if the observed gain is
  **at least 20 percentage points on each version**, for example 25% to
  45%. A smaller statistically detectable gain misses that target. The
  test does not establish a lower bound of 20 points on the underlying gain.
- A gain driven entirely by increased compliance would leave improved
  move choice at a given token count unresolved. For each model, compare
  the same boards where both prompts report zero. Show numerators and
  denominators even when few survive. Treat an empty subset as unavailable.
  Restricting to these replies can preferentially select easier boards.

## Cases and presentation

The [sampler](../../../src/visual_hanoi/factorial.py) takes six-disk states
with all pegs occupied and the largest disk off goal C. Treat A/B swaps as
one layout. The 180 layouts include six from [earlier probes](../data/rank-development.toml)
and 24 from the [calibration](suppression-v1.md). Exclude all 30 and both
orientations of each. Group the 150 remaining layouts by the pair of optimal
actions obtainable by swapping A and B. Sample 16 without replacement per
group and orient half each way. Each of the six directed actions is uniquely
optimal on eight boards. This prevents a constant move from benefiting from
action imbalance. Exclude these 48 layouts and their mirrors from future
confirmation. The 102 left are available if the later study uses six disks.

Use [fixed seeds](../configs/factorial-v1.toml) for board selection, order
and palettes, and a separate seed for prompt scheduling. Shuffle 15 prompt
slots within each board, then randomly assign the three core rows to their
paired slots, independently by board. Keep the assignment together across
the two guessing conditions and both models. Issue the two models' requests
for each prompt consecutively, alternating which model starts by board.
The manifest saves the schedule and the [tests](../../../tests/experiments/visual_hanoi/test_factorial.py)
pin its digest.

Run `gpt-6.3-astra` and `gpt-6.2-astra` at low effort, 4,096 maximum
output tokens, without tools or prior turns. Use the [plain camera
request](../../../src/visual_hanoi/design.py) from the calibration. Every
request for a board gets the same 640 × 400 unnumbered PNG and user text.
The [prompt bank](../notes/prompt-candidates.toml) provides system text only.
`fable_02` is identical to `codex_03` and receives no extra calls.

The nine exploratory prompts are `short`, `codex_01`, `codex_05`–`07`
and `fable_04`–`07`. Testing all of them on the same boards costs more
than using a subset but keeps difficulty matched. The contemporaneous
`short` and `explicit` controls replace any reliance on historical scores.
Total generations are 48 × 15 × 2 = **1,440**, including 576 core requests.

## Scoring and secondary checks

Use the [first reply](../../../src/visual_hanoi/probe.py) once, with no
retries or replacements. A usable reply has an explicit zero in
`usage.output_tokens_details.reasoning_tokens`, consistent usage and exactly
`MOVE X Y` after trimming surrounding whitespace. X and Y must be distinct
uppercase peg letters A, B or C. Only a [legal move that reduces shortest
distance by one](../../../src/visual_hanoi/board.py) is optimal. A scorable
illegal move counts toward suppression alone. Positive counts, malformed
replies, illegal moves, detours and refusals all score zero on the primary
outcome. A known-charge refusal counts as a failure even without a move.
Stop on operational errors, truncation, unverifiable usage for an answer
or insufficient budget. Make no prompt selection or inference on partial data.

Report the following descriptively with the [analysis code](../../../src/visual_hanoi/factorial_analysis.py).

- For every prompt and model, report zero counts, usable moves, legal
  moves, raw optimal moves regardless of token use, primary successes,
  positive counts, invalid formats and refusals out of 48.
- For each prompt, show how often both models were usable on the same
  board. Flag **24/48** as the earlier 50% screen. Show overlap changes
  from `explicit`, coverage by optimal action and accuracy on the jointly
  usable subset. This screen measures suppression alone.
- Within each model, show paired accuracy on shared zero-count boards
  for every core prompt pair, then on shared usable boards. Look first
  at the two relaxations versus the ban within each guessing condition.
  Show the change from removing the guessing sentence in each row and
  how that change differs from the original row. Report 6.3's primary
  gain minus 6.2's to address the tentative version prediction.
- Treat individual edits, interactions, version differences and any
  exploratory prompt ranking as leads only. A gain averaged across
  relaxations cannot identify planning alone or establish that both
  relaxations work. A first move cannot demonstrate a complete plan.

## Test and sample size

The board is the unit. For each version sum the two binary outcomes
in each row on each board. Under the sharp null that reassigning the
three wordings changes no response score, any of the three row totals
is equally likely to land in the original-ban slot. Keep the pair of
guessing settings intact. At a fixed total, a smaller sum in the ban
slot means a larger gain. Count all assignments giving a sum at most
the observed one, including ties, and divide by 3⁴⁸. The scorer counts
these possibilities by accumulating a distribution of sums.

This [paired randomization test](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.permutation_test.html)
preserves difficulty and the assignment scheme. Treating all replies as
independent would ignore repeated boards. Use the larger of the two
p-values for the [claim about both versions](https://stat.ethz.ch/CRAN/web/packages/twoCoprimary/vignettes/overview.html).
If either sharp null holds, passing both requires passing that true null's
test, even if model results are correlated. The test assumes no carryover
between requests. It tests the sharp null with a directional contrast.
It cannot rule out heterogeneous effects that offset each other.

**Planning simulation.** The earlier `explicit` prompt had 12 successes
in 48 requests across the two versions on 24 [calibration boards](../notes/findings.md#move-quality).
Use 25% as an illustrative baseline for each model, with 45% in each
relaxed row. The table shows the probability of detecting a positive
change on **one model** when the true gain is 20 points. These are
simulations, with no new model replies.

| Response assumptions | 24 boards | 48 boards |
| --- | ---: | ---: |
| Independent replies at those rates | 70.3% | 94.5% |
| Correlation 0.5 between the two replies within a row | 55.7% | 84.3% |
| Shared easy or hard board, independent replies given difficulty | 78.2% | 97.6% |

At 48 boards, if model results were independent, the chance of both
passing would be about 89% in the first scenario and 71% in the second.
Dependence and true rates are unknown. This motivated 48 boards while
preserving room for 100 fresh starts. The study can miss real changes,
especially on the smaller shared-zero subsets.

To reproduce, use CPython 3.13.12, 100,000 replications per scenario,
one continuous `random.Random` stream per scenario. Generate 48 boards
in order per replication, scoring the first 24 and all 48 with `row_test`.
For each board draw twice per row in table order, success if `random() < p`.
Use seed 20261219 for independent replies. With 20261221, draw the first
answer then copy it if a new draw is below 0.5, otherwise draw the second
independently. With 20261220, first draw once per board, using rates
(0.05, 0.25, 0.25) if below 0.5 and (0.45, 0.65, 0.65) otherwise.

## Execution and interpretation

Use [the runner](../README.md#inspect-offline) with `--factorial` and a
**$12 total ceiling**. Ten times the last calibration's $0.667360 gives
an estimate of $6.67. Prompt length and reported reasoning can change it.
Keep [rates](../configs/probe.toml), input counting before each generation,
the maximum $0.18432 reservation per generation and [shared ledger
controls](../../../docs/accounting.md). Commit and push the reviewed
revision before live use. Review unscored transcripts and images with
the user before interpreting `results.jsonl` or `factorial.json`.

Zero reported tokens cannot rule out internal computation. These results
cover the sampled synthetic views, single moves and two model aliases
at execution time. They cannot establish a mechanism, transfer to a more
capable model or predict how many disks either version can solve in a game.
