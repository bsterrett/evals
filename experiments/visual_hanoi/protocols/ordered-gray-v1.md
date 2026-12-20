# Do grayscale and brightness order change the first move?

Prospective study `visual-ordered-gray-v1`, 2026-12-20. GPT-6 (Codex)
with GPT-6 subagents. The [user's questions, predictions and thresholds](../notes/findings.md#grayscale-and-brightness-order)
precede data collection. The earlier color probe is exploratory.

## Outcomes

Each success is an optimal first move with zero reported reasoning tokens
on the single assigned attempt. Keep failures in the denominator. An
optimal move reduces the [shortest path to C](../../../src/visual_hanoi/board.py)
by one. All cases have three legal moves and one optimum.

We will test two claims about the mean success probabilities **on these
20 boards**, separately calculating the components on each model.

1. **Grayscale.** The advantage from removing hue averages less than
   20 percentage points on each Astra. Compare the original and reversed
   grays to their own color counterparts, weighting the two assignments
   equally. A large loss also satisfies this one-sided claim. Report the
   sign and size of each difference. This cannot establish equivalence
   in both directions.
2. **Brightness order.** Each ordering improves success relative to its
   high-contrast shuffle, and the two ordered success rates differ by
   less than 10 points in absolute value, on each Astra. An effect
   limited to one direction, or two equally poor directions, would
   undermine that prediction.

Report each comparison even if the joint claim fails. An observed gain of
at least 20 points is practically meaningful. A gap of exactly 10 points
misses the user's similarity criterion. Distinguish observed differences
from statistical evidence. A failed test can be inconclusive.

## Boards and images

The [case list](../data/ordered-gray-v1.toml) fixes states, original color
indices and shuffled brightness values. The [config](../configs/ordered-gray-v1.toml)
pins this file and the [prompt bank](../notes/prompt-candidates.toml) by
SHA-256. Each state locates disks from smallest to largest. None of the
20 positions or its A/B mirror appeared in requests in the seven earlier
live runs, including the earlier game's intermediate turns. The human
preview preceded the study. No model replies on the new images informed
selection.

At each size from three through seven, A and B require moving disk 1,
C and D disk 2. Each start has split stacks with the largest off C.
With three disks, all four fully occupied positions meeting this condition
require moving disk 1. Include one fully occupied position and three with
one empty peg. At each larger size, A and C are fully occupied and B and
D have one empty peg. The occupancy mix, stacks, correct actions and
distances can vary across sizes. Treat size comparisons descriptively.
Four unique boards per size guard against relying on just one example
of each required disk. Sixteen repetitions estimate variation on a fixed
image. They cannot supply the coverage of additional layouts.

Use unnumbered 640 × 400 orthographic [camera images](../../../src/visual_hanoi/render.py).
The smallest diameter is 52 pixels and each step adds 20 pixels.
Only disk colors vary within a board. The peg geometry, labels, shading,
background and projection are fixed.

| Condition | Assignment by disk rank |
| --- | --- |
| `color-original` | Original colors indexed by the board's stored order |
| `gray-original` | Grays matching those base colors, in the same order |
| `color-reversed` | Reverse that board's assignment to its disks |
| `gray-reversed` | Reverse the gray assignment in the same way |
| `color-alternate` | Alternative hues with the original rounded base grays |
| `gray-shuffled` | A nonmonotone assignment of the high-contrast levels |
| `gray-lighter` | Same levels, smallest darkest and largest lightest |
| `gray-darker` | Same levels, smallest lightest and largest darkest |

The six-disk boards reuse the previous gray assignments in A, B, B, A
order. Other sizes have fixed permutations. The base gray is rounded
0.299 R + 0.587 G + 0.114 B, with ordinary shading applied afterward.
This matches approximate base brightness, with no guarantee of equal
perceived brightness. The high-contrast levels are evenly spaced from
48 to 208 inclusive and rounded to integers. The shuffle and its reversal
are paired across A/B and C/D. Comparing the ordered schemes only to
the earlier grays could confound order with contrast. Use the alternate
hues as a separate descriptive check.

## Presentation and response handling

The [schedule](../../../src/visual_hanoi/ordered_gray.py) independently
shuffles all 160 images in each of 16 rounds with the fixed seed. Send
each pair of model requests consecutively, with each model first eight
times per image. Total generations are 20 × 8 × 16 × 2 = **5,120**.
Use `gpt-6.3-astra` and `gpt-6.2-astra` at low effort with 4,096
maximum output tokens, the same `fable_05` system instruction, and
the [camera question](../../../src/visual_hanoi/design.py) including
“Ignore color.” Only the disk count changes in the question. Give no
tools, history, example moves or brightness key. Scheduled repetitions
are unconditional, with no retries or replacements.

Require consistent usage with an explicit zero in
`usage.output_tokens_details.reasoning_tokens`. Trim surrounding whitespace
and require exactly `MOVE X Y` with distinct uppercase peg letters A–C.
A positive count, a known-charge refusal, invalid format, illegal move or
legal detour scores zero. An operational error, truncation, missing or
inconsistent usage on an answer, or insufficient budget stops the run.
Preserve partial records but draw no conclusions from an incomplete run.
Apply the [same scoring checks](../../../src/visual_hanoi/factorial_analysis.py)
to every trial.

## Statistical decisions

The question is whether repeated requests on the specified images support
the two predictions. Estimate each percentage-point difference by subtracting
the observed success rates. Every board has equal weight. Each matched hue
arm has 640 replies per model, and each high-contrast scheme has 320.
Use a conservative one-sided binomial tail bound, allowing different
probabilities across boards. A test for any difference from zero would
leave the meaningful upper limit and the similarity margin unresolved.

Allocate 0.025 per claim, limiting the chance of any false claim to 0.05.
Within each claim require **all** component tests on **both** models to
pass at 0.025. If a claim is false at least one required null is true,
so passing the entire claim requires rejecting that true null. This
[intersection–union rule](https://stat.ethz.ch/CRAN/web/packages/twoCoprimary/vignettes/overview.html)
does not require independence between tests. Per-model or per-size
patterns alone have no separate confirmatory status.

For equal arms of n trials each, let D be successes in the first arm
minus successes in the second. The statistic n + D counts first-arm
successes plus second-arm failures. To test that the true rate difference
is below margin d, evaluate the inclusive lower tail at n + D of a
binomial with 2n trials and probability (1+d)/2. Use 1 instead if n + D
is less than one count below the boundary mean n(1+d), or above it.
[Hoeffding's comparison in Tang and Tang, Theorem 2.1](https://arxiv.org/pdf/1908.10024#page=2)
bounds this tail for independent binary outcomes with unequal probabilities.
For any larger null mean the binomial lower tail can only decrease.
The [analysis](../../../src/visual_hanoi/ordered_analysis.py) evaluates
the cutoff with integer arithmetic.

| Required component per version | Criterion on observed successes |
| --- | --- |
| Matched gray gain below 20 points | Gray minus color ≤ 93 out of 640 |
| Lighter-with-size beats shuffled | Lighter minus shuffled ≥ 26 out of 320 |
| Darker-with-size beats shuffled | Darker minus shuffled ≥ 26 out of 320 |
| Directions within 10 points | Both one-sided tests pass, absolute difference ≤ 6 out of 320 |

Only the first row enters claim 1. The remaining rows enter claim 2.
The cutoffs reflect sampling uncertainty. For example, 20 extra successes
in one direction out of 320 give a 6.25-point observed gap but insufficient
evidence to exclude a true gap of 10 points.

**Planning calculations.** Assume independent replies with constant rates
within each arm for illustration. With a 50% gray and 40% color rate,
the probability of excluding a 20-point gain on one model is 95.2% at
four boards per size and 72.5% at two. At four boards per size and a 55%
versus 35% true ordered advantage, the individual superiority test passes
with probability 99.9%. Precision for similarity is much lower. At 50%
in both directions it passes only 39.3% of the time on one model, or
about 15.4% on both if independent. With only two boards per size, even
equal observed counts cannot pass that test. To reproduce, sum the
products of the two binomial count probabilities over pairs satisfying
the cutoff. At two boards per size the gray cutoff is 39 out of 320.
These illustrative calculations do not forecast the models' true rates.

The tail bounds assume independent calls conditional on fixed inputs and
schedule. Shared provider state, dependence between repeats or a changing
model can limit that interpretation. Report any evidence of such changes.
The bounds do not account for drawing new layouts. These cases cannot
establish internal computation, the number of forward passes, performance
on new or more capable models, or reliable completion of full games.

## Reliability and secondary measurements

For each model and size, report the **observed 95% screen** on the first
five schemes in the table. Require 304/320 optimal zero-count replies.
Report each board out of 80 (76 meets 95%) and each exact image out of
16 (16 meets 95%). Show all eight combined separately, with 487/512
meeting 95%. This is a descriptive threshold, not a lower confidence
bound. Do not select the best palette to pass the screen.

For each image count distinct moves, how often two replies disagree out of
all pairs with valid syntax, and the same calculation among usable replies
(valid syntax and zero count). Fewer than two leaves the rate unavailable.
Flag complete consistency only if all 16 replies are syntactically valid
and identical. Count perfect images separately, requiring all 16 optimal
with zero reported reasoning. Full consistency at a size requires complete
consistency on every image in the specified set.

For each scheme and size report legal and optimal counts regardless of
reasoning, suppression and format failures, and disk-1 choices out of legal
zero-count replies. Separate positions where disk 1 should stay or move.
Show denominators, leaving empty rates unavailable. Also show all legal
disk choices to check how conditioning on zero changes the mix.

## Execution and evidence

Use [the runner](../README.md#inspect-offline) with `--ordered-gray`
and a **$32 total ceiling**. At the previous [224-request probe](../notes/findings.md#color-and-disk-count)
average, 5,120 generations would cost $22.89. Keep the same [prices](../configs/probe.toml),
input counting, maximum reservation of $0.18432 per generation and
[shared campaign accounting](../../../docs/accounting.md). Require the
reviewed revision committed and pushed before live use. Keep raw images,
events, configuration, source fingerprint, responses and checksums local.
Review the unscored transcripts with the user before interpreting
`ordered-gray.json` or recording any finding.
