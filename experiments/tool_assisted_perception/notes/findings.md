# Findings: tool-assisted perception

Scope: probes of the [tool-assisted perception experiment](../README.md). Everything
here is exploratory. Work is Claude Fable 5.2's (Claude Code) except what the
README's list of user contributions names.

One probe has run. The [smoke check of the code sandbox](../README.md#smoke-check-of-the-code-sandbox)
is recorded in the README.

## Current reading

The pointing target as built is too easy to test anything. Both Astras answer it
without tools to about one pixel at the ruler, so code has no error left to remove and
the two models cannot be told apart. This rests on one probe of ten clean synthetic
images. It supports no claim about either model's perception on harder images.

## Probe 1: pointing with and without code

Planned on 2026-12-21. The user approved the run on 2026-12-21 with a $15 ceiling.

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

### Result

Exploratory. Run `20261222T060857Z-pointing-probe-v1-live-56ce124f`, 2026-12-21 from
22:08 to 22:15 Pacific, at commit `b50fa92`. All 40 trials completed and all 40
replies gave an answer. The run settled $1.75.

Automated scores, from the run's `summary.json`. The error is the reported number
minus the generator's crossing. One ruler unit is 8 pixels.

| Model | Condition | Median error, units | Largest error, units | Median error, degrees | Trials that used the tool |
| --- | --- | ---: | ---: | ---: | ---: |
| GPT-6.3 Astra | No code | 0.074 | 0.181 | 0.046 | 0 of 10 |
| GPT-6.3 Astra | Code | 0.037 | 0.067 | 0.020 | 10 of 10 |
| GPT-6.2 Astra | No code | 0.046 | 0.181 | 0.025 | 0 of 10 |
| GPT-6.2 Astra | Code | 0.037 | 0.067 | 0.020 | 10 of 10 |

The largest error without code, 0.181 units, is 1.4 pixels at the ruler and 0.11 of a
degree at the arrow.

The measurement cannot resolve much below a tenth of a unit. Replies are rounded to
one decimal place, and the generator's crossing differs from the crossing recovered
from the pixels by up to 0.07 units. The errors without code are therefore at most
about twice what the measurement can resolve.

What the saved replies and code show, from Claude Fable 5.2's reading of the run's
transcripts and event log:

- With code the two models gave the same answer on all ten images. Without code they
  gave the same answer on five of ten and never differed by more than 0.2 units.
- Answers without code took 46 to 199 reasoning tokens.
- Without code, the answers to an image and its mirror summed to between 99.9 and
  100.2 for both models, so neither leans up or down.
- Offered the tool, both models used it in every trial, in two to four calls. Every
  trial fitted a straight line to the shaft's pixels and extended it to the ruler. No
  trial drew a line on the image or showed itself an image.
- In all 20 code trials, the first code that read the image already said where the
  arrow was. In 19 it named a range of columns that began within 3 pixels of the
  shaft's tail and stopped within 7 pixels of the arrowhead's base. In the other it
  read one pixel, which lay on the shaft's centre line. Nothing run earlier in those
  trials had looked at the image, so each model had placed the arrow to a few pixels
  from the image alone.

**The user's reading**, written on 2026-12-21 after the transcripts and before the
agent's analysis: "My main observation is that the guesses without tool assistance
are already pretty accurate. Tool assistance doesn't seem to provide significant
uplift but there isnt much room for improvement. I haven't studied the accuracy of
the unassisted answers in depth but perhaps there is less accuracy than there
appears - maybe we should be measuring this at a higher precision to see a better
effect? But I doubt that - I think this is too easy a test to be meaningful."

**Interpretation.** The scores agree with the user's reading. The task is at ceiling
for both models without tools. The guess, that both models gain about equally from
code, was not tested, because neither had an error for code to remove. Measuring more
finely would not change this. The gap between the conditions is at most about a tenth
of a unit, less than one pixel, and no difference between the models that small would
bear on the experiment's question.

That the models place the arrow to a few pixels unaided is an inference from the
numbers their code started with. It was not measured directly.

Limits. The images are clean renders: flat colours, smooth edges, one arrow, an
upright ruler, no clutter, at full resolution. Ten images came from one generator.
Nothing here says how either model does on a photograph, a three-dimensional scene, a
low-contrast or blurred image, or a moving one. The probe did not test drawing a line
and looking again, because no trial did so.

Checks on the run. The prompt carried no answer, the answer key stayed local, and the
ten PNG files hold only pixel data (header, image data and end chunks). No request
failed.

Cost. A request without code settled at $0.016 to $0.022. A request with code settled
at $0.063 to $0.083, of which $0.03 is the container. The estimate before the run was
about $8, four to five times too high, because the models reasoned for a few hundred
tokens at most. Reported usage was not checked against billing.

Raw evidence is local only: the run folder under
`artifacts/runs/tool_assisted_perception/` in the primary working tree, which Git
ignores. It holds the transcripts, the event log with raw responses, the per-trial
results and the summary.
