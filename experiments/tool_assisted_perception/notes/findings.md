# Findings: tool-assisted perception

Scope: probes of the [tool-assisted perception experiment](../README.md). Everything
here is exploratory. Work is Claude Fable 5.2's (Claude Code) except what the
README's list of user contributions names.

No probe has run. The [smoke check of the code sandbox](../README.md#smoke-check-of-the-code-sandbox)
is recorded in the README.

## Probe 1: pointing with and without code

Planned on 2026-12-21. The user approved the run on 2026-12-21 with a $15 ceiling.
Not yet run.

- **Question.** On a still image, how far off is each Astra when it extends a short
  arrow to a ruler by eye, and how much closer does each get when it is offered the
  code tool?
- **User's guess.** Given on 2026-12-21, before the run, by choosing among four
  offered answers: when the code tool is offered, both models gain about equally. The
  other answers were that 6.3 gains more, that 6.2 gains more, and that neither gains
  much. The user gave no guess for how far off the models are by eye, and no reason.
- **What will be looked at.** Each trial's error in ruler units and in degrees, and
  the median for each model with and without code. Whether each model used the tool
  when it was offered, and what its code did: measured the arrow, or drew the line
  and looked again. Replies with no answer.

Ten development images (five scenes and their mirrors), two models, two conditions,
40 trials, medium reasoning effort, run ceiling $15. The task, prompts and limits are
in the [README](../README.md#tasks), the
[runner](../../../src/tool_assisted_perception/pointing_probe.py) and the
[config](../configs/pointing-probe-v1.toml).
