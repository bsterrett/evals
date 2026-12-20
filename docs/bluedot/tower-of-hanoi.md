# Can Astra solve the Tower of Hanoi from pictures alone?

**Visual planning · Prompt calibration and early gameplay · December 2026**

Moving the smallest disk is always legal. Can a model tell when the
shortest solution requires leaving it alone?

I want to know how many disks GPT-6.3 Astra can reliably stack compared
with GPT-6.2 Astra, given a fresh picture after each move and no tools.
In the [planned comparison][plan], the model must gather disks from three
pegs onto one, moving one top disk at a time. A larger disk can never
sit on a smaller one.

## Seeing the board and choosing a move

I found it hard to compare disks on different pegs and asked for a
[separate size test][width]. On two images, both models identified the
wider of two disks when asked directly. On the same images, both missed
the optimal move each time. Did they notice the size difference during
play, without a prompt directing their attention to those disks?

## Can the prompt itself get in the way?

One prompt said “Do not plan” while asking the model to solve a planning
problem. I predicted that relaxing this restriction would help. In a
[preregistered comparison][test] of six prompts on 48 six-disk boards,
success required an optimal first move with zero reported reasoning tokens.

With looser restrictions, success was 6.8 percentage points higher for
6.3 and 1.0 point higher for 6.2. Both missed my 20-point target.
For 6.3, the share of replies meeting the token requirement rose from
79% to 93% even as the **share of optimal moves fell** from 46/96 (48%)
to 80/192 (42%).

One of nine [exploratory prompts][moves] invited planning without writing.
Both models gave legal moves with zero reported reasoning tokens on all
48 boards. Astra 6.3 was optimal on 22 and 6.2 on 17. On the 19 boards
where a larger disk had to move first, each was optimal just three times.

## What remains open

Both models solved the [pilot’s single three-disk game][pilot]. Their
reliable disk limits remain unknown. A zero count cannot rule out internal
planning. Measuring the benefit of writing a solver would require a
comparison with tools enabled.

Planning without written steps would leave a [reasoning monitor](chain-of-thought-monitoring.md)
less to inspect. One high-stakes decision we might want to catch is a
model [choosing to train its own successor](self-distillation.md).

*Study direction and transcript review by [@bsterrett][roles]. Brief by GPT-6
(Codex) with GPT-6 subagents.*

[plan]: https://github.com/bsterrett/evals/blob/3409a26169f269daf3096fc02112509ce237bbe1/docs/research/visual-hanoi.md
[width]: https://github.com/bsterrett/evals/blob/3409a26169f269daf3096fc02112509ce237bbe1/experiments/visual_hanoi/notes/findings.md#independent-disk-width-probe
[test]: https://github.com/bsterrett/evals/blob/3409a26169f269daf3096fc02112509ce237bbe1/experiments/visual_hanoi/notes/findings.md#did-the-planning-ban-cost-optimal-moves
[moves]: https://github.com/bsterrett/evals/blob/3409a26169f269daf3096fc02112509ce237bbe1/experiments/visual_hanoi/notes/factorial-v1.md#which-disk-moved
[pilot]: https://github.com/bsterrett/evals/blob/3409a26169f269daf3096fc02112509ce237bbe1/experiments/visual_hanoi/notes/findings.md#exploratory-observations
[roles]: ../../README.md#how-the-work-is-done
