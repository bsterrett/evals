# What changed during the Hanoi run?

Exploratory reanalysis on 2026-12-20 of
`20261220T195949Z-visual-ordered-gray-v1-live-4ef2c080`.
GPT-6 (Codex) with GPT-6 subagents checked a follow-up analysis by
Claude Fable 5.2 (Claude Code) supplied by the user. No new model calls.
See the [original results](ordered-gray-v1.md#verification-and-limits)
and the [proposed game study](complete-games-proposal.md).

The user asked “maybe OpenAI swapped the served version of the model out
in the middle of the experiment?” and “would spreading the experiment
out over multiple days help?”

## What we observed

There were 16 shuffled rounds over the same 160 images per model.
Each cell below measures the first move on one exact input, across time.
Success means an optimal move with zero reported reasoning tokens.

**6.2 changed most on particular images.** The strongest split of the
run was about 100–104 minutes after the first request. Here are selected
examples at minute 104, chosen after viewing the responses. Counts vary
because the split cuts through a shuffled round.

| Input | Before | After |
| --- | ---: | ---: |
| 3A, shuffled high-contrast gray | 9/9 | 0/7 |
| 4B, reversed colors | 0/9 | 6/7 |
| 4C, reversed colors | 1/8 | 7/8 |
| 4C, original gray | 5/9 | 0/7 |
| All 6.2 requests | 776/1,423 (54.5%) | 657/1,137 (57.8%) |

On 3A the two observations bracketing the change were at minutes 101.6
and 106.2. Nothing in that sequence locates a change to a particular
second. Scores moved in opposite directions on different pictures.
The apparent shift is much less visible in the overall score.

**6.3 had unusually variable round totals.** Each round covered exactly
the same inputs. The standard deviation of the 16 accuracy percentages
was 3.57 points, versus 2.33 points from randomly reordering each image's
outcomes. The corresponding variance ratio is 2.35. The typical
fluctuation was about 1.53 times as large. There was no comparably clear
single break on 6.3.

## How we checked

The [compact replies](ordered-gray-v1-moves.csv) give the success matrix.
Use the same 0/1 scoring as the [preregistration](../protocols/ordered-gray-v1.md).
For each model, hold fixed the total number of successes on each image
and randomly redistribute its 16 results across the rounds. This tests
whether independently permuting the timing of each image could readily
produce the observed pattern. It accommodates arbitrary differences in
image difficulty. It assumes the time labels are interchangeable under
the reference model. Rejection cannot distinguish shared round effects,
a change in probabilities, or dependence between requests.

| Statistic | 6.2 observed | 6.2 shuffle tail | 6.3 observed | 6.3 shuffle tail |
| --- | ---: | ---: | ---: | ---: |
| Similarity of first and second halves, lower tail | 0.309 | 0.0012 | 0.724 | 0.895 |
| Largest time split score, upper tail | 29.53 | 0.00032 | 18.39 | 0.543 |
| Variance of round totals, upper tail | 21.12 | 0.185 | 32.61 | 0.00194 |

These are exploratory shuffle frequencies, not the probability of a
model change. The scan accounts for searching times within that statistic.
It does not account for choosing diagnostics, models or examples after
looking at the data. Fable explored roughly a dozen statistics. Its
reported scan tail near 0.005 and our estimate differ in numerical
precision. We could verify the location and direction of the pattern,
but lack Fable's exact run arguments and output to explain the discrepancy.

- **Half similarity.** Average success in rounds 1–8 and 9–16 separately
  for each image. In each half subtract its board mean and its palette
  mean, then add back the overall mean. Correlate the two sets of 160
  residuals. A low correlation means the images that outperform their
  board and palette in the first half tend not to be the same ones in
  the second. The shuffled mean on 6.2 was 0.492.
- **Time scan.** Use the local `call_started.at` times in `events.jsonl`
  relative to the first start. The [run record](findings.md#grayscale-and-brightness-order)
  gives its path and hash. At each of 87 splits from minute 8 to 180
  inclusive in two-minute steps, for each image with k of 16 starts before
  the split and observations on both sides, multiply the squared change
  in success rate by k(16−k)/16. Sum across images, take the maximum,
  and redo the entire search for each shuffle. Scores for 6.2 at minutes
  100, 102 and 104 were 29.48, 29.40 and 29.53 respectively.
- **Round totals.** Compute the population variance across the 16 counts
  of successes out of 160. The exact expectation under independent
  shuffling is the sum over images of p(1−p), where p is the observed
  success fraction on that image. For 6.3 it is 13.867.

The Monte Carlo checks above used 50,000 shuffles per model with seed 24579976 and
the inclusive add-one tail (extreme shuffles plus one, divided by 50,001).
Independent code rederived the observed statistics from the saved calls.
The following checks change the assumptions or subset.

- Preserve the alternating first model by shuffling separately within
  odd and even rounds for each image. The 6.2 scan tail was about 0.00044
  and the 6.3 variance tail about 0.00124.
- Keep all 160 replies from a round together. Assign four odd and four
  even rounds to the first half, the others to the second. Of all 4,900
  assignments, six had half similarity as low as the chronological one
  on 6.2. This allows correlated outcomes within a round, while still
  assuming interchangeable whole rounds within each parity.
- Exclude all of board 3A. The 6.2 peak shifts to minute 100 with a scan
  tail near 0.006. Excluding 3A, 4B and 4C together takes it to 0.33.
  These exclusions were chosen after inspection. They show concentration,
  and do not disprove a wider change.

## What we can infer

No request or response carried a different model name within a version.
All 5,120 responses had the same reported effort and default service tier,
521 input tokens, zero reported cached reads and no backend fingerprint.
The longest gap from a reply to the next start was about 2.25 seconds.
Neither metadata nor the timing patterns identify who or what changed.
Sampling noise, differences between serving configurations and a
version change are possible explanations. A sharp change in weights is
only one of them. A routing or numerical change could matter most on
images with two close alternatives. We cannot observe those alternatives'
probabilities here.

OpenAI's [API guidance](https://developers.openai.com/api/reference/overview)
recommends pinning where available. The public
[6.2](https://developers.openai.com/api/docs/models/gpt-6.2-astra) and
[6.3](https://developers.openai.com/api/docs/models/gpt-6.3-astra) pages
listed only undated IDs when checked on 2026-12-20. I found no public
confirmation of a swap in the [API changelog](https://developers.openai.com/api/docs/changelog).
This does not exclude an unannounced change. One three-hour run supplies
no estimate of how often any change will recur.

As an example, suppose two answers are nearly tied on one image and a
different pair is nearly tied on another. A small shift in their relative
probabilities could improve one image and hurt the other. Neither model
would have to remember a previous call. A single streak can also occur
with unchanged probabilities. The reason to investigate here is the
joint timing pattern across images, not that any one sequence looks odd.

The observed matched gray-minus-color contrast stayed negative in both
halves for both models. Using round differences, means were −2.19 and
−5.47 percentage points for 6.3 and 6.2. The corresponding standard
errors were 1.35 and 1.81 points **if rounds were independent**. This
is a useful sensitivity check for the 20-point question, not a new
guarantee of independence. Retain the counts and qualify generalization.
