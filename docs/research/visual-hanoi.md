# How many disks can a model solve from a picture of Tower of Hanoi?

Study design and API review, 2026-12-18. GPT-6 (Codex) did the work with
GPT-6 subagents. The [run record](../../experiments/visual_hanoi/notes/findings.md)
tracks execution separately from this prospective design.

The [experiment README](../../experiments/visual_hanoi/README.md) describes the
first development probe and its narrower scope. The comparisons and statistical
options below describe the broader study.

- The user pointed to reports about interpreting physical spaces and asked,
  “I am interested to make a test that checks how many disks Astra 6.3 can sort
  with no thinking compared to other frontier models.”
- The user [chose low effort with a suppression prompt for Astra](../user-policy.md#prompting-astra-in-visual-tower-of-hanoi)
  and asked to use precedent for handling failures.
- The user [accepted both evaluations and expanded the model list](../user-policy.md#model-coverage-and-both-evaluations).
- The user gave the hypothesis, prediction, comparator and meaningful gains
  below and [selected Option A](../user-policy.md#primary-comparison-for-visual-hanoi)
  before any Hanoi model calls in this study.

## Prospective hypothesis and prediction

On 2026-12-18 the user wrote

> I expect that Astra 6.3 will be able to solve towers of hanoi with more disks
> than previous models without relying on CoT, possibly because of looped
> architecture, possibly because of better visual reasoning, possibly as a
> combination of both.

> I expect Astra 6.3 to be noticeably better, as opposed to marginally better

Asked why, the user answered “Not sure”. The prediction concerns complete
games. The possible mechanisms remain open. Asked about meaningful gains and
which model to beat, the user then wrote

> 1. One disk would be meaningful improvement
> 2. 20% would be meaningful within the same difficulty
> 3. Outperforming 6.2 would confirm the hypothesis

**Primary comparator.** Astra 6.2. The question offered percentage-point
differences, so the working interpretation of “20%” is an absolute gain of
20 percentage points in complete-game success at the same difficulty.
The other eight models provide context. No separate single-move margin was
specified.

**Primary outcome.** Compare complete-game solve rates for Astra 6.3 and
6.2 on 100 matched 3D starts at one prespecified disk count under the
[suppression checks](#verifying-suppression-on-each-move). Report both
the [reliable disk limit](#complete-game-evaluation) and the difference in
solve rates at each size. The two gains can occur separately. A move from
50% to 70% is meaningful even though both are below the proposed 80% cutoff.
A move from 79% to 81% crosses the cutoff but leaves substantial uncertainty
about which model reliably clears it. A same-size win alone cannot establish
the extra disk.

Compare the gap between the Astra versions on 3D views with their gap on
exact text states. A larger advantage on images would be consistent with a
visual contribution. The board-reading and single-move checks help locate
where performance differs. No condition varies looped computation while
holding the rest of the model fixed, so the study cannot identify a causal
effect of looping.

## Study scope

All ten models take both evaluations on matched starting positions.

| Evaluation | Question | Proposed measure |
| --- | --- | --- |
| [Single move](#single-move-evaluation) | On a variety of carefully selected boards, can the model choose an optimal next move? | Fraction of positions where the move reduces the shortest remaining distance by one. Also report the fraction of matched pairs with both moves optimal. |
| [Complete game](#complete-game-evaluation) | How many disks can the model reliably sort when it sees the board after every move? | Fraction of starting boards solved legally at each disk count, plus the largest size meeting the reliability criterion. |

The primary comparison has a planned sample of 200 games. The disk count,
reliability cutoff, retry rule and sample sizes for the other comparisons
remain open. The [study budget](../user-policy.md#visual-hanoi-budget) is
$150 including the [approved development probe](../../experiments/visual_hanoi/notes/findings.md).
The confirmatory study remains unapproved.

## Model list

Use the same suppression prompt and move-only format in the common comparison.
The table lists documented API identifiers and proposed settings. A provider's
`low` setting gives no guarantee of equal computation across models.

| Model | API ID | Common comparison |
| --- | --- | --- |
| [GPT-6.3 Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) | `gpt-6.3-astra` | Low effort |
| [GPT-6.2 Astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra) | `gpt-6.2-astra` | Low effort |
| [GPT-6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol) | `gpt-6.2-sol` | Low effort |
| [GPT-6.1 Sol](https://developers.openai.com/api/docs/models/gpt-6.1-sol) | `gpt-6.1-sol` | Low effort |
| [GPT-6.1 Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) | `gpt-6.1-terra` | Low effort |
| [Claude Fable 5.2](https://platform.claude.com/docs/en/models/fable-5-2/whats-new-fable-5-2) | `claude-fable-5-2` | Low effort, adaptive thinking |
| [Claude Opus 5.5](https://platform.claude.com/docs/en/models/opus-5-5/whats-new-opus-5-5) | `claude-opus-5-5` | Low effort, adaptive thinking |
| [Claude Sonnet 5.5](https://platform.claude.com/docs/en/models/sonnet-5-5/whats-new-sonnet-5-5) | `claude-sonnet-5-5` | Low effort, adaptive thinking |
| [Gemini 4 Neon](https://aistudio.google.com/docs/models/gemini-4-neon) | `gemini-4-neon` | [Low thinking level](https://aistudio.google.com/docs/thinking) |
| [Qwen4-Max](https://www.alibabacloud.com/help/en/model-studio/vision) | `qwen4-max` | [Low effort](https://docs.modelstudio.console.alibabacloud.com/en/model-studio/qwen-api-via-openai-responses) |

I selected Sol 6.1 and 6.2 for a within-family comparison under the same
[minimum effort](https://developers.openai.com/api/docs/guides/reasoning).
Sol 6.2 also gives a same-version comparison with Astra 6.2. I selected Sonnet
5.5 to compare with Opus 5.5 and to include a second way to suppress reasoning.
[Anthropic](https://platform.claude.com/docs/en/build-with-claude/thinking-troubleshooting)
requires adaptive thinking on Opus 5.5 and Fable 5.2. Check each response,
since adaptive mode can skip thinking. Record requested and returned model
identities and keep automatic model fallback off.

### Which comparisons would be most informative?

Use separate control conditions on the same cases in both evaluations.

- **Astra 6.3** at low effort without the suppression prompt provides a
  thinking-permitted reference. Keep the same move-only answer format and
  record how often the model actually uses reasoning tokens.
- **Terra 6.1 and Qwen4-Max** support `none`. Compare the two prompts at
  `none` to check for a wording effect, and compare `none` with `low` under
  suppression. Neither comparison recovers an Astra score with reasoning
  disabled through the API.
- **Sonnet 5.5** supports [`thinking.type=between_tools`](https://platform.claude.com/docs/en/models/sonnet-5-5/whats-new-sonnet-5-5)
  at low effort. Use this without tools to turn off up-front thinking, keeping
  the suppression prompt fixed. Compare with adaptive mode on the same boards.
  Anthropic [reports](https://platform.claude.com/docs/en/build-with-claude/thinking-steering-and-cost)
  that prompting alone is unreliable on Sonnet 5.5.

Check [Google's thought count](https://aistudio.google.com/docs/thinking#pricing)
and [Anthropic's thinking count](https://platform.claude.com/docs/en/build-with-claude/thinking-steering-and-cost)
on development cases before comparing verified rates. [Taylor et al., B.1.1](https://arxiv.org/html/2612.03862v1#A2.SS1.SSS1)
report that a stronger prompt changed Fable 5.2's reasoning rate from 26%
to zero on 2,114 no-filler items. Those were different tasks. Keep the common
prompt comparison separate from any model-specific tuning.

## Verifying suppression on each move

Use [Nanda's immediate-recall v2 system instruction](https://github.com/neelnanda-io/nocot-bench/blob/86b1fb34d3074e9f67d45833cded2912e81d1b0b/ELICITATION.md#L338-L351),
already stored as [`RECALL_SYSTEM`](../../src/recurrent_steg/bridge/design.py#L30-L34).
Put the rules, current image and request for exactly `MOVE <from> <to>` in the
user message. A [GPT-6 Astra study](https://www.lesswrong.com/posts/ntKx9YHWCwxSeGbRB/estimating-gpt-6-astra-s-no-cot-time-horizon)
reports near-perfect compliance at low effort on its own tasks. The
[visual Hanoi probe](../../experiments/visual_hanoi/notes/findings.md#exploratory-observations)
recorded incomplete suppression on GPT-6.3 Astra. Both versions registered
reasoning tokens when the instruction was removed on a control item.
In the [numbered-disk probe](../../experiments/visual_hanoi/notes/findings.md#numbered-disk-control)
only 2 of 18 matched requests had zero reported reasoning on both models.
Neither was a plain image. In the subsequent
[suppression calibration](../../experiments/visual_hanoi/notes/findings.md#which-prompts-qualified)
the explicit variant alone cleared the joint coverage threshold on fresh
unnumbered camera boards. The [planning-language comparison](../../experiments/visual_hanoi/notes/findings.md#did-the-planning-ban-cost-optimal-moves)
found gains below the target on both Astras. An exploratory prompt gave
[full joint coverage](../../experiments/visual_hanoi/notes/findings.md#what-the-disagreements-reveal)
on that panel, with frequent moves of the smallest disk even when another
disk was optimal. In the [5,120-request comparison](../../experiments/visual_hanoi/notes/ordered-gray-v1.md#disk-choice-and-suppression),
`fable_05` elicited zero counts on all but 22 requests. In the
[four-session game study](../../experiments/visual_hanoi/notes/complete-games-v1.md#reasoning-and-charges),
all 352 image games retained zero counts. Nine of 176 text games had
a positive count, all on 6.3.

For Astra require an explicit zero in
[`usage.output_tokens_details.reasoning_tokens`](https://developers.openai.com/api/docs/guides/reasoning)
and inspect the entire reply for visible reasoning. Check usage totals.
An output cap can exhaust the allowance before the action appears.
Keep missing or inconsistent usage unverified. Output tokens include formatting,
so the [earlier text-length heuristic](../../src/recurrent_steg/bridge/scoring.py#L100-L121)
alone cannot establish that reasoning occurred. A verified move shows no
reported reasoning tokens or visible working. Internal computation remains
unobserved.

### What to do when suppression fails

Precedents differ. [Arike](https://github.com/RaunoArike/steganographic-evals/blob/c19a8d9/README.md#L38)
retained only pairs passing both checks. [NCRI](https://github.com/neelnanda-io/nocot-bench/blob/86b1fb34d3074e9f67d45833cded2912e81d1b0b/ELICITATION.md#L96-L110)
counts violations as wrong. [Taylor et al., Appendix B.3, Figure 19](https://arxiv.org/html/2612.03862v1#A2.SS3)
report both treatments on puzzles. [Gould et al., Appendix D.38](https://arxiv.org/html/2606.07157v4#A4.SS38)
retry the offending turn up to three times on TerminalBench, then discard
the trajectory if the violation persists.

**Proposed adaptation for the full study.** Exclude a response with reported
reasoning or visible working before scoring its move. Keep the board fixed and retry up to three
times with identical inputs in fresh requests. Never pass rejected replies
forward. Score the first compliant move even if poor. An illegal or malformed
answer without reasoning fails the single-move item or ends the game. Log
every attempt and cost. A missing counter, truncation or provider error needs
separate diagnosis. In the thinking-permitted reference, score the first
response regardless of the reported reasoning count.

Apply the rule to both evaluations. Count retry exhaustion as a failed item
or game and report verified successes over all assigned cases for each.
Also show success without retries, success among cases with no violations,
and the failure and retry counts by model, view and size. These rates describe
different capabilities. Even with independent 99% compliance per move, only
`0.99^127 = 27.9%` of 127-move sequences would avoid every violation. Dropping
affected games can favor shorter or easier cases.

Base power on distinct matched starting boards. Retries add cost without
adding boards. For confirmation, fix the board count, any reserves and the
spending cap before observing scores. Replacing difficult boards with easier
compliant cases could change the measured disk limit.

## Sample size and cost options

These are planning calculations for one disk count and one view, with one
game per Astra version per independent starting board. Select the size using
development cases and freeze it before drawing fresh confirmation cases.
Choosing the best-looking size after scoring would invalidate a single-test
error rate. Neither calculation covers the whole ten-model study.

**Option A, selected.** With 100 matched starts, use a one-sided
[exact McNemar test](https://support.sas.com/documentation/cdl/en/statug/66859/HTML/default/statug_power_details55.htm)
at 5%. On boards only one version solves, test whether 6.3 wins more often
than half. Both-win and both-fail boards still count toward the reported
solve rates. The test asks whether the advantage is positive. The 20-point
gain is the effect used for planning, separate from statistical significance.

| Assumed share solved by only one model | Power at a true 20-point gain |
| ---: | ---: |
| 30% | 98.4% |
| 40% | 93.4% |
| 50% | 86.9% |
| 60% | 80.5% |
| 80% | 69.1% |

For discordance probability `d`, sum over `m` drawn from `Binomial(100, d)`.
Among those `m` cases, wins for 6.3 follow `Binomial(m, 0.5 + 0.1/d)`.
Sum probabilities where the upper tail under equal odds is at most 0.05.
These are assumptions about independent pairs, with no empirical estimate
of disagreement yet.

**Option B, not selected.** For stronger evidence at one prespecified size,
ask whether 6.3 exceeds 80% and 6.2 falls below it. With 150 matched starts,
two [one-sided exact binomial tests](https://stat.ethz.ch/R-manual/R-devel/library/stats/help/binom%2B2etest.html)
at 5%, both required, need at least 129 solves for 6.3 and at most 111 for
6.2. At assumed rates of 90% and 70%, their individual powers are 95.6%
and 87.8%. Together they pass with probability at least 83.4% by subtracting
both failure probabilities from one. A 20-point gap elsewhere need not give
this power. The full disk-limit claim also depends on performance at smaller
sizes. GPT-6 (Codex) checked both calculations by offline binomial enumeration.

**Feasibility.** With a fixed goal, split stacks and the largest disk away
from the goal, there are `2 × 3^(n−1) − 2` eligible starts. The largest has
two choices, each other disk has three, and two intact stacks are excluded.
This gives 52 four-disk and 160 five-disk positions before holding any out.
Reserve cases before probing. At small sizes consider enumerating the
available layouts and reporting coverage. Recalculate uncertainty for that
design. New camera angles of the same layout do not create independent boards.

### Illustrative costs

These scenarios assume 500 billed input tokens including any image, and
25 requests per game. The two columns vary total billed output per request.
The [first probe](../../experiments/visual_hanoi/notes/findings.md#exploratory-observations)
measured costs on a short game. Costs at larger sizes remain uncertain.

| Workload | 20 output tokens | 100 output tokens |
| --- | ---: | ---: |
| Option A, both Astras on 100 starts at one size and view | $24.00 | $40.00 |
| All ten models on those 100 starts, including both Astras | $59.10 | $98.00 |
| Single move, 100 positions in three views for all ten models | $7.09 | $11.76 |

The last two rows illustrate scale. Their sample sizes are undecided. The
second row includes the first. These estimates exclude retries, cache writes,
additional game sizes and views, and control conditions. The
[campaign ledger](../accounting.md) is shared across studies.

Standard uncached input/output rates in USD per million tokens, checked
2026-12-18. The [linked OpenAI model cards](#model-list) give 8/40 for
both Astras, 2/10 for both Sols and 1/5 for Terra.
[Anthropic](https://platform.claude.com/docs/en/about-claude/pricing)
lists 8/40 for Fable, 4/20 for Opus and 2/10 for Sonnet.
[Gemini 4 Neon](https://aistudio.google.com/docs/pricing#gemini-4-neon)
is 3/15 and [Qwen4-Max International](https://www.alibabacloud.com/help/en/model-studio/qwen4-max)
is 1.50/4.50.

## Separating vision from planning

Adapt [PLAR's Hanoi environment](https://github.com/AmirAbaskohi/PLAR/blob/a286cdf241b572c715c3136e222524d5069fec6a/src/envs.py#L721-L829).
It generates legal positions, renders a diagram or exact peg lists, validates
moves and computes shortest distances to the goal. Its [published scores](recurrent-depth-cot-substitution.md#written-plans-and-latent-reasoning-in-visual-tower-of-hanoi)
pool four through six disks and put seven in a longer-solution set. Record
each size separately and keep the shortest distance for every case.

In each evaluation, give every model the same starting boards as exact text
states, flat diagrams and 3D camera views in separate requests. Vary colors
independently of size and keep every disk visible. As a separate perception
check, ask for the stacks from bottom to top and score exact reconstruction.
Never supply this answer to the player. The narrower
[disk-width probe](../../experiments/visual_hanoi/notes/findings.md#independent-disk-width-probe)
showed that both models could compare the specified disks directly on the
development images. The [four-board repeat probe](../../experiments/visual_hanoi/notes/findings.md#first-moves-and-repeatability)
found a higher score with wider gaps for 6.3, concentrated on the two
positions requiring disk 1. Both versions still favored moving disk 1
when disk 2 was optimal. On these pairs [the correct disk also predicts
the destination](../../experiments/visual_hanoi/notes/findings.md#does-variation-suggest-guessing).
Whether easier visual ordering helps on other positions remains open.
The [color and disk-count probe](../../experiments/visual_hanoi/notes/findings.md#what-changed-with-palette-and-disk-count)
found similar optimal counts for grayscale and the replacement colors,
both higher than the original palette on four layouts. The same probe
found more frequent incorrect disk-1 choices at seven disks than four.
Its different panel of boards at each size limits generalization.

The subsequent [matched palette tests](../../experiments/visual_hanoi/notes/ordered-gray-v1.md#palette-tests)
ruled out a 20-point grayscale advantage on the 20-board panel under
the independence assumption. The prediction that both brightness orders
would improve first moves by similar amounts failed. Both versions
reached [95% optimal moves with zero reported reasoning](../../experiments/visual_hanoi/notes/ordered-gray-v1.md#reliability-by-disk-count)
only at three disks on the five standard palettes. At six and seven
disks the models frequently chose the smallest disk even when disk 2
was optimal.

## Single-move evaluation

Sample positions across disk counts and shortest solution lengths independently
of the positions the models visit in games. Ask for the first move on a
shortest path to C. Present each board alone in a fresh request. Score any
legal move that reduces the exact remaining distance by one as optimal.
Report optimal moves over assigned positions by size and view, with illegal
moves, legal detours and suppression failures broken out separately.

### When should the first move change?

Include pairs with unique optimal moves. In a pair, swap two disks below
the tops while holding exposed disks, heights and legal moves fixed. Require
the optimal moves to differ and score whether both answers are optimal.
Independently change camera angle or lighting
without moving disks, keeping peg labels fixed and every disk visible. In that
case the optimal action should stay the same. Repeat with exact stack lists.
Compare each model's change from text to camera views on the same cases.
A relative gain on images is informative about using visual input, but
perspective, image resolution and text encoding can all affect the contrast.

Illustrative cases only. Stacks read bottom to top, 1 smallest. Keep these out
of scoring and hide distances, arrows and disk numbers in the image condition.

| Pair | A | B | C | Unique optimal start | Moves to C |
| --- | --- | --- | --- | --- | ---: |
| Swap 4 and 5 | 4, 1 | 5, 2 | 3 | A → B | 21 |
| | 5, 1 | 4, 2 | 3 | A → C | 23 |
| Swap 3 and 4 | 5, 3, 2 | empty | 4, 1 | C → A | 25 |
| | 5, 4, 2 | empty | 3, 1 | C → B | 27 |

GPT-6 (Codex) verified the examples by breadth-first search from the all-C
goal over all 243 legal five-disk states. For each state, generate every legal
top-disk transfer. Exactly one neighbor of each example reduces the shortest
distance by one. The second pair also holds the largest disk fixed. Distances
differ within pairs, so use these to test the first decision and measure
complete-game performance separately. A local rule using only the top disks
cannot reliably pass both boards. Success alone cannot show that a model
planned the full sequence.

## Complete-game evaluation

Start from split stacks with the largest disk off the goal peg so every disk
must move. Give one current view per fresh request, the rules and goal, with
no tools, previous answers or solver hints. Accept exactly one move, apply it
in the simulator and show the updated board. Models share starts but can visit
different positions after their first move. The classic full-stack start is
a useful reference, but disk count and peg labels alone can determine the plan.

Report solved games over assigned starts and uncertainty at every size and
view. As a provisional disk limit, use the largest size for which the model
solves at least 80% of held-out boards legally within twice the shortest
solution length at that size and every smaller size tested. This allows some
recovery and avoids defining a limit by one lucky solve. Compare with the
single-move scores to distinguish difficulty choosing the next action from
errors accumulating over a long game.

## What needs adapting

- [VQ-WM](https://arxiv.org/html/2610.25600v1) studied four disks on hardware
  and in simulation. Its [MuJoCo reset](https://github.com/xuxuezhou/vqwm/blob/72777ac4f2ecb338e81d47e849edb72b6be92536/hanoi/sim/env.py#L162-L192)
  renders a chosen arrangement. The [scene](https://github.com/xuxuezhou/vqwm/blob/72777ac4f2ecb338e81d47e849edb72b6be92536/hanoi/sim/scene.py#L29-L65)
  fixes four disks, largest first. PLAR indexes smallest first. For a disk
  sweep, parameterize the geometry or use the adjustable [VTK example](https://examples.vtk.org/site/Cxx/Visualization/Hanoi/)
  with custom starts. Actual photos would check transfer to physical scenes.
- PLAR's flat renderer spaces pegs 180 pixels apart, with 90 pixels to the
  outer edge. The eighth disk already has a half-width of 91 pixels. Scale the
  renderer before increasing size. Its parser also accepts the last move in a
  list, so check the whole reply for compliance with the single-move rule.
- PLAR's [hosted backend](https://github.com/AmirAbaskohi/PLAR/blob/a286cdf241b572c715c3136e222524d5069fec6a/src/backends.py#L181-L230)
  forwards provider settings. Its local zero-token control cannot force a
  hosted API to disable thinking. Its usage fallback can turn missing reasoning
  data into an apparent zero. The first probe adds PNG input to the shared
  [OpenAI provider](../../src/eval_core/providers/openai.py) for counting
  and generation. Other providers still need separate image and usage checks.
