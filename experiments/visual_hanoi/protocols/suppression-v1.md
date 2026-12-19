# Can the same prompt suppress reported reasoning on both Astras?

Prospective protocol `visual-suppression-v1`, 2026-12-18. GPT-6 (Codex) prepared
the design with GPT-6 subagents. The user [chose the scope, size and minimum
usable fraction](../../../docs/user-policy.md#suppression-before-comparisons-with-reasoning-enabled).
Asked which instruction would work best, the user answered “no specific
prediction”. This calibration exceeds the usual probe size, so its rules
and fresh cases are specified before the run.

## Decision

Test whether any one common instruction yields usable first replies from
**both models on at least 12 of the same 24 boards**. Count a board once per
instruction. For example, if each model complies on 12 different boards and
the sets do not overlap, the joint count is zero. The threshold is an absolute
count, independent of performance under the current prompt.

A usable reply has an explicit zero reported reasoning count, consistent
usage, and exactly one `MOVE X Y` after trimming outer whitespace. X and Y
must be distinct uppercase peg letters in A, B, C. A scorable illegal move
still measures suppression. Report legality and optimality separately.
Count positive reasoning, refusals and invalid formats as failures. Never
retry or replace a response. An operational error, missing usage, inconsistent
counts or a budget stop leaves the run incomplete. Make no selection from
a partial run.

Report all three joint counts and per-model counts. Among qualifying prompts,
prefer the highest joint count. Break ties in order of current, short, explicit,
favoring continuity and then the shorter alternative. Freeze that ordering
before considering move quality. If none qualifies, the current experiment
cannot support the intended no-CoT comparison. If a prompt produces mostly
illegal or constant moves, flag this even if it clears the suppression screen.
Success at suppression alone does not validate the gameplay benchmark.

## Inputs

Run `gpt-6.3-astra` and `gpt-6.2-astra` at low effort on the same plain,
unnumbered 640 × 400 camera views and the same first-move question used in
the rank probe. Both models previously reported reasoning on the permitted
control, and only 6.3 did so under suppression in the
[rank probe](../notes/findings.md#numbered-disk-control). Here every
request uses a suppression instruction. No tools or prior turns are supplied.
Only the system message varies within each board and model.

| Instruction | Change from the current prompt |
| --- | --- |
| Current | Reuse [immediate recall](../../../src/recurrent_steg/bridge/design.py#L30-L34) as a contemporaneous baseline. |
| Explicit | Append the [zero-token condition and permission to guess](../configs/suppression-v1.toml). |
| Short | Replace the entire instruction with the [two-sentence alternative](../configs/suppression-v1.toml), leaving out the injunction against planning. |

The [sampler](../../../src/visual_hanoi/suppression.py) enumerates six-disk
layouts with all three pegs occupied and the largest disk off goal C.
Treat exchanging A and B as a mirror. Remove the six earlier
[rank layouts](../data/rank-development.toml) and their mirrors. The first
two probes' six-disk layouts are among those six. Sample 24 of the 174
remaining mirror classes without replacement. Choose an orientation and
palette once per board. Exclude these cases and their mirrors from subsequent
confirmation. The [fixed seeds](../configs/suppression-v1.toml) determine
the boards, colors and order. The manifest records the realized schedule.

Each block of six boards uses each of the six prompt orders once. Alternate
which model goes first by block. There are 24 × 3 × 2 = 144 generation
requests. Revisiting fewer layouts would estimate repeat variability better
but would cover fewer board configurations.

## Interpretation and limits

The 24 boards are the units of comparison. Report the matched transitions
between each alternative and the baseline, and note whether either model
accounts for most failures. Do not infer a general success rate above 50%
from passing a screen on this set. Under an illustrative model of independent
boards with a constant joint success rate, the probability of meeting 12/24
is 21%, 58% or 89% when that rate is 40%, 50% or 60%, respectively. These
are binomial upper tails from 12 through 24, per prompt. Selecting the best
of three on these same cases can overstate its future performance.

The prompts differ in wording and length. Guessing instructions may change
move quality directly. An explicit zero describes the provider's token
accounting and cannot establish absence of internal computation. Results
only cover these model versions, views and single moves. They cannot
establish performance in long games, with other providers, or on more
capable models.

## Execution and review

Use [the shared settings](../configs/probe.toml) and [runner](../../../src/visual_hanoi/probe.py)
with `--suppression`. The approved total ceiling is $3.00. At 479 input and
7–61 output tokens per call, the previous camera range, 144 generations would
cost about $0.59–$0.90 before cache effects. The changed prompts may alter
both token counts. Preserve the existing per-call reservation and shared
ledger controls. The [offline commands and live safeguards](../README.md#inspect-offline)
apply. Commit and push the approved revision before any generation. Review
the raw prompts, images and replies with the user before interpreting
`coverage.json` and `results.jsonl`.
