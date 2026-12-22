# Tool-assisted perception

Scope: when GPT-6.3 Astra appears to see what GPT-6.2 Astra cannot, how much comes from
interpreting the same images better, how much from choosing better images to look at,
and how much from computing on them with code. Exploratory. One smoke check and one
probe have run. The probe found the pointing target, as built, too easy to test
anything: both models answer it without tools to about a pixel
([findings](notes/findings.md)).

Work here is Claude Fable 5.2's (Claude Code) unless listed below. The
[design review](notes/design-review.md) records how the design got here: the critique
of the user's original design, two reviews by an Astra model, and the points that are
still weak or unchecked.

User contributions:

- The question: "does Astra 6.3's uplift in perceptual ability come from better tool
  use in addition to better perception, and to what extent does each contribute?"
  (2026-12-21, [design notes](https://docs.google.com/document/d/1v4xE7Oi6Ce4favmyJZEfcWKSZaWJEIDxnWSW7J_F0X4/edit?tab=t.0)).
- The prediction, made on 2026-12-21 before any run here: tool use carries more of the
  uplift than native perception. The reason: "Part of it is the existing results from
  ToH - 6.3 doesn't seem to have significant uplift over 6.2. Another part is that it
  just seemed like a better explanation of what I was seeing in the demos - like if
  Astra could solve the passcode demo without drawing wireframes then the wireframes
  are just performative in the demo and perhaps that actually reduces the
  impressiveness."
- Swapping models between the stages of a task, used below in
  [two forms](#swapping-models-between-stages).
- Two tasks, rotation direction and the shell game, and generating them synthetically
  so that difficulty can be varied.
- The choice to run this separately from visual Tower of Hanoi, and the
  [budget](#budget).
- The first probe: pointing with and without code, chosen over starting with video.
- The reading of that probe, before the agent's analysis: "I think this is too easy a
  test to be meaningful."
- Seeking a second reviewer and relaying its two reviews.

## Question

Demonstrations of Astra 6.3 show it reading fine detail from video, such as a phone
PIN from thumb movement or where a person is looking. Some show wireframes drawn over
the video. The question is whether results like these come from the model seeing
better, from the model using tools better, or both.

The [visual Hanoi findings](https://github.com/bsterrett/evals/blob/codex/visual-hanoi/experiments/visual_hanoi/notes/findings.md)
(on the `codex/visual-hanoi` branch) are the background. With no tools and no reported
reasoning, neither Astra led consistently on first moves from still images: 6.3 was
ahead at three to five disks and behind at six and seven. That study says little
about seeing. Both models scored 20/20 on its disk-width judgments, which shows only
that those judgments were easy.

## What could differ between the models

Four things could produce a difference. The design gives each its own comparison.

| Source | Meaning |
| --- | --- |
| Interpreting | Getting more out of the same images, with no tools. This includes reasoning about them, so it is unaided visual problem solving, not perception alone. |
| Acquiring | Choosing which moments, frame rates and crops to look at. |
| Computing | Writing code that measures or redraws the images it was given. |
| Native video handling | What Astra 6.3's own video tool does beyond handing over frames. Astra 6.2 cannot be given this. |

The user's prediction was made before "tool use" was split this way. Which of
acquiring, computing and native handling it refers to is an
[open decision](#open-decisions).

## What the API gives each model

Read on 2026-12-21 from the model pages for
[GPT-6.3 Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) and
[GPT-6.2 Astra](https://developers.openai.com/api/docs/models/gpt-6.2-astra) and the
[video understanding guide](https://developers.openai.com/api/docs/guides/tools-video-understanding).

| | Astra 6.3 | Astra 6.2 |
| --- | --- | --- |
| Direct input | Text, image, audio | Text, image |
| Video | Only through the `video_read` tool | Not supported |
| Code interpreter, hosted shell | Supported | Supported |
| Function calling | Supported | Supported |

The guide says the model "works agentically to inspect different parts of the video
file". Each `video_read` call names a time range, a frame rate, a frame size and an
optional crop, and receives frames back. The tool itself does no tracking, geometry
or drawing. In client execution mode our own code serves the frames, so every request
can be logged and the exact pixels returned can be saved.

Two further differences, from the same pages and
[OpenAI's announcement](https://openai.com/index/introducing-gpt-6-3-astra/):

- Astra 6.3 encodes video frames together, which uses fewer tokens than separate
  images. Each `video_read` call carries a `compression` value for this. Frames sent
  to either model as ordinary images do not get this treatment.
- Astra 6.3 has a persistent reasoning mode for work across many tool calls. Runs here
  use a fixed reasoning effort for both models.

Also read that day, and not exercised:

- The [function calling guide](https://developers.openai.com/api/docs/guides/function-calling)
  says "For functions that return images or files, you can pass an array of image or
  file objects instead of a string." A frame-reading tool of our own, usable by both
  models, therefore looks possible.
- The [Code Interpreter guide](https://developers.openai.com/api/docs/guides/tools-code-interpreter)
  lists PNG, JPEG, GIF, ZIP and TAR among supported files and no video format. It
  names inspecting images (crop, zoom, read pixels) as a use "with gpt-6.3-astra".
- A 1 GB container costs $0.03 per 20-minute session
  ([pricing](https://developers.openai.com/api/docs/pricing)).
- The [image guide](https://developers.openai.com/api/docs/guides/images-vision) has
  one sizing row for the Astra family. At `high` detail an image is not shrunk until
  it needs more than 2,500 patches of 32 pixels, which is 1600 × 1600. A patch costs
  1.2 tokens, so a 1024 × 1024 image is 1,229 tokens, about $0.01. The video guide's
  example of four 768 × 432 frames is about 1,616 tokens before compression.

### Smoke check of the code sandbox

On 2026-12-21 each model received one request for each of two questions, at low
effort with the hosted Code Interpreter
([script](../../src/tool_assisted_perception/code_view_check.py)). Run
`20261222T015514Z-code-view-check-live-b1434d56` settled $0.20, which includes $0.03
per request for the container. The script was committed after the run. Its transcripts
are local-only under `artifacts/runs/tool_assisted_perception/`.

- **Can code open an attached image?** Yes for both. Each model's code found the
  attached PNG in `/mnt/data` and printed the exact value of the requested pixel.
- **Can the model see an image its code made?** Yes for both. Each ran the supplied
  drawing code, then `display(...)`, received an image output, and answered without
  printing or computing the digits. Astra 6.3 gave all six digits. Astra 6.2 gave
  five and read a 6 as a 0.

The digits were drawn small and enlarged, so they were blurred, and the two models
saw different digits. One trial per model says nothing about which reads better. The
check establishes only that both models have the same two abilities in this sandbox,
so a comparison of the same images with and without code gives them equal access.
Whether reported token usage covers every turn of the tool loop was not checked
against billing.

## Background on the demonstrations

Read on 2026-12-21. None of this was reproduced.

- **Phone PIN.** An
  [Android Authority interview](https://www.androidauthority.com/gpt-6-3-astra-phone-pin-guessing-intelligence-interview-3747449/)
  with the company behind it reports five videos, with the right four-digit PIN among
  Astra 6.3's ten guesses in four. Every model had code execution. The clips had
  sound, and no silent versions were tested. The prompt is private. The result
  therefore cannot be assigned to seeing, to code or to audio.
- **OpenAI's tennis example.** The announcement says Astra added the ball's trail to
  the original video. The overlay there is something the model made as output.
- **Gaze.** The Astra reviewer reports that the creator published the prompt and that
  it asks for an eye-tracking application with iris tracking, head-pose estimation
  and visible gaze rays. Claude Fable 5.2 could not read that source: the mirror was
  behind a bot check. If the report is right, the wireframes come from a program the
  model was asked to write, and nothing shows whether the gaze estimates are correct.

These support the user's suspicion that the demonstrations involved tools. They do
not show which parts needed them, or which parts are specific to Astra 6.3.

## Design

### Conditions

A condition fixes two things: how the model gets its evidence, and whether it may
compute on it.

| Evidence | Who chooses the images | Models |
| --- | --- | --- |
| Fixed | We do: evenly spaced, or picked from ground truth as a reference | Both |
| Common reader | The model, through a function tool of ours with the same options as `video_read` | Both |
| Native reader | The model, through `video_read` in client mode | 6.3 only |

| Computation | Meaning |
| --- | --- |
| None | The model answers from what it sees. |
| Code | The hosted code sandbox, limited to the images the model already has. |

Each comparison isolates one source:

- Fixed evidence, both models, no code: **interpreting**.
- Fixed evidence against the common reader, same budget: **acquiring**.
- Common reader against native reader, Astra 6.3 only: **native video handling**.
- The same evidence with and without code: **computing**.

Budgets are set in advance as a number of frames and pixels. They are not matched to
the tokens a model chose to spend, because that depends on its strategy. What each
model actually used is recorded separately.

### Two tracks

**Still images.** One image per item, with and without code, on both models. This
separates interpreting from computing with nothing else in the way: no sampling, no
tracking, and the same access for both models. The task is the pointing target.

**Video.** Silent synthetic video, no code at first, under the three evidence
conditions. This separates interpreting, acquiring and native video handling. It is
the track closest to the demonstrations, and `video_read` is the one documented tool
that Astra 6.3 has and Astra 6.2 lacks. Code and audio come later as separate
variables.

### Swapping models between stages

The user's design assigned the stages of a task to different models. It is used in two
forms, and a third check isolates the last stage.

**Selection swap (video).** One model chooses frames through the common reader. The
saved frames then go to a fresh session of either model with no tools and none of the
first model's words.

| Who chose the frames | Who interprets them |
| --- | --- |
| Even spacing | 6.2, 6.3 |
| Reference selection from ground truth | 6.2, 6.3 |
| 6.2 | 6.2, 6.3 |
| 6.3 | 6.2, 6.3 |
| 6.3 through the native reader | 6.2, 6.3 |

If both interpreters do better on Astra 6.3's frames, 6.3 is better at acquiring. If
6.3 does better whoever chose, it is better at interpreting. If each does best on its
own frames, the two skills are matched to each other. If even spacing does as well as
anything, choosing adds little on that task. Three limits apply:

- Every selector gets the same budget. Otherwise a model that asks for more frames
  looks like a better selector.
- A crop can give away the selector's answer, for example a close-up of one cup at the
  end of a shell game. The first version allows choosing moments and frame rates only.
- A replay drops the first model's reasoning and history, so a gap between live
  reading and replay is not all selection.

**Build swap (code).** The user's original form: one model proposes a tool, one builds
it, one uses its output. Programs that output the answer have no reader stage and are
analysed separately from those that produce an annotated image. It runs after the two
tracks have shown where the models differ, under these rules:

- Tools are proposed and built on development items, frozen, and run mechanically on
  held-out items, so a builder cannot write the answer into its output.
- One build is one sample. Each combination of roles needs several independent builds,
  with trials grouped under the build that produced them.
- A tool runs once per item and both readers get the identical saved result.
- Each model's own first-choice proposal is scored, not the best of several.

**Graded annotations (reader stage alone).** On the pointing target, we draw the
extended line ourselves: exact, slightly off, moderately off and misleading. This
shows how well each model uses a perfect aid, how sensitive it is to error in one,
and whether it trusts a wrong one. Trusting the line counts as an error only when the
image visibly contradicts it, so the misleading error must be larger than what the
model detects unaided. It needs no code and no builds.

### Testing the prediction

Three claims of increasing strength have to be kept apart.

| Claim | What would support it |
| --- | --- |
| Tools help Astra 6.3 | Its accuracy rises when the tool is offered. |
| Tools contribute to its advantage | Its accuracy rises more than Astra 6.2's does. |
| Tools account for most of its advantage | The rise in the gap is larger than the gap without tools. |

The user's prediction is the third. If both models gain equally from a tool, the tool
matters but is not where Astra 6.3's advantage lies.

Shares of a gap in percentage points are fragile. They distort near 0% and 100%, and a
gap near zero makes any share meaningless. Where a task has a graded setting, the
comparison is the setting at which each model reaches a fixed accuracy, such as 75%:
the angle between targets, or the number of frames. The second is a measure of
efficiency, which a model can improve without improving its final accuracy. A probe
reports accuracy per condition and no shares.

Results are compared by what was offered, not by what was used. Models reach for a
tool on the hard items, so trials where a tool was used are not comparable with
trials where it was not. Whether a model chose to use a tool is recorded as its own
outcome. Recognizing when its own seeing is not enough may be one of the things Astra
6.3 does better.

### Rules for every run

- Every item has exact ground truth from the generator.
- A reference algorithm must recover the answer from the pixels actually delivered at
  every setting meant to be solvable. Items made ambiguous on purpose are kept apart
  and measure which answer a model prefers.
- Items come in pairs with opposite answers: a mirrored copy, and for video the same
  frames in reverse order. A pair counts as one scene.
- Video is silent and the camera does not move, until each becomes a variable.
- Both models get the same reasoning effort, fresh sessions and interleaved order.
- Items are generated from seeds. Development seeds are for probes and for building
  tools. Held-out seeds are for confirmatory runs.

## Tasks

| Task | Track | Graded setting | What makes it hard without tools |
| --- | --- | --- | --- |
| Pointing target | Still | None in the first version: the answer is a number, so each trial gives an error in degrees | Extending a short line by eye |
| Shell game | Video | Number of swaps, frames per swap, share of the clip with nothing happening | Seeing every swap within a frame budget |
| Rotation direction | Video | Perspective strength | A size or speed difference of a few percent |
| Keypad taps | Video, later | Viewing angle, tap speed, keypad size | Mapping a fingertip onto unlabeled keys |

**Pointing target.** An arrow whose shaft stops well short of what it points at. This
is a still version of the gaze demonstration. A model can judge by eye, measure the
shaft's angle in code, or draw the extended line and look again.

The version built for the first probe
([generator](../../src/tool_assisted_perception/pointing.py),
[images](data/pointing-dev-v1/)) is a 1024 × 1024 image with a blue arrow 160 pixels
long on the left and a vertical ruler on the right, numbered 0 to 100 at 8 pixels per
unit. The model reports the number at which the shaft's line crosses the ruler. In
the ten development images the arrow's tip is 607 to 730 pixels from the ruler, so
the line must be extended about four times the arrow's length, and one ruler unit is
0.53 to 0.64 of a degree at the arrow. Shaft length, resolution and clutter are
fixed.

The earlier plan was several lettered targets with the angle between them as a graded
setting. A numeric answer replaced it for the probe for two reasons. Ten images at
five angles would give two right-or-wrong answers per angle in each cell, too few to
place a threshold, while a numeric answer gives an error in degrees from every trial.
Targets closer than about four degrees also crowd their labels at this image size.
The lettered version remains the closer match to "which object is being pointed at",
and the errors measured here can set its angles.

A reference solver recovers each answer from the PNG alone, to within 0.08 units on
all ten development images. The small differences come from how the image library
fills the arrow's edges, so an answer is known to about a tenth of a unit.

This version is not hard without tools. In the
[first probe](notes/findings.md#probe-1-pointing-with-and-without-code) both models
answered every image by eye to within a fifth of a unit. The table's last column
states what the task was meant to make hard, and for this version it did not hold.
Whether to harden the pointing target or replace it is undecided.

**Shell game.** The video track needs a task where the choice of frames matters. A
clip with long idle stretches and short bursts of fast swaps has that property: at a
fixed budget, evenly spaced frames miss swaps and well-chosen frames do not. Every
swap must stay visible at the file's full frame rate. If a swap falls entirely between
two frames of the file, the answer is gone and no processing recovers it. Failure may
still come from bookkeeping over many swaps, as in Hanoi, so the number of swaps is
varied separately from the frames per swap.

**Rotation direction.** A silhouette drawn without perspective is identical for an
object turning one way and its depth-mirrored twin turning the other. At that extreme
there is no right answer. Perspective adds evidence in a measurable amount: the near
side is drawn larger and moves faster. The user's radius and viewing distance are one
setting, their ratio, as long as zoom keeps the object the same size on screen. Camera
height helps only if a floor is visible or the question says the camera is above. The
object has no rotational symmetry and turns well under half a turn between delivered
frames, or the direction is lost to sampling whatever the perspective. The spinning
dancer itself is widely discussed, so an unfamiliar object avoids recited answers,
and the question fixes the viewpoint, for example "seen from above". A very clear
version belongs in every probe, because a model may fail at direction for reasons
unrelated to ambiguity.

**Keypad taps.** An abstract fingertip taps an unlabeled grid seen from behind or at
an angle. This is the closest to the PIN demonstration. Scenes are synthetic only.

## Order of work

This order is the agent's proposal. Each step is a probe with its own approval. It
was written before the first probe ran. That probe's result reopens it, and the user
has not yet chosen the next test.

1. **Pointing target, with and without code, both models.** Run on 2026-12-21
   ([runner](../../src/tool_assisted_perception/pointing_probe.py),
   [config](configs/pointing-probe-v1.toml),
   [result](notes/findings.md#probe-1-pointing-with-and-without-code)). Ten
   development images, which are five scenes and their mirrors, and 40 trials. Both
   models at medium reasoning effort. In the code condition the prompt offers the tool
   and does not require it. The task proved too easy: without code, no answer from
   either model was more than 0.2 units from the truth.
2. **Build the video tools.** A generator, a frame server for the common reader and
   for `video_read` in client mode, and a replay runner. Three things need a smoke
   check first: a function tool returning images to Astra 6.2, the `video_read` client
   loop, and whether `video_read` and the code tool can be offered together.
3. **Calibrate the video task with fixed frames.** Even spacing against reference
   selection at two or three budgets, both models. This shows whether choosing frames
   can matter on the task at all, and where each model's accuracy falls off.
4. **Common reader against fixed frames, both models, and the native reader for 6.3.**
5. **Selection swap.**
6. **Later:** code on video, the build swap, audio. Graded annotations can run at any
   point after step 1.

The main alternative is to start with the video track, since it is closest to the
demonstrations. It cannot start today because its tools do not exist yet.

## Open decisions

- What to test next, now that the first probe found the pointing target too easy. The
  user decides.
- The prediction. "Tool use" now covers acquiring, computing and native video
  handling, and the user has not said which is expected to carry the advantage. The
  first probe was meant to test computing and could not, because neither model had an
  error for code to remove.
- The accuracy that defines a threshold, and how large a difference would matter. In
  visual Hanoi the user treated 20 percentage points as meaningful.
- The generator. The user says Blender and ffmpeg are installed on this system. They
  were not on the shell's PATH on 2026-12-21, and finding them is deferred. Simple
  shapes under a hand-written projection are enough for the pointing target. Shading,
  shadows and motion blur need Blender.
- Whether to test Astra 6.3 on fixed frames packed into a short video, which would
  separate its joint frame encoding from its choice of frames.

## Budget

The user set $10 for the first probe and no fixed cap for the rest
([policy](../../docs/user-policy.md#budget-for-tool-assisted-perception)), then
approved the probe's run with a $15 ceiling. The campaign ceiling in the shared ledger has not been raised for this experiment. It is
pinned by the visual Hanoi worktree until that study's last session on 2026-12-22,
and this branch's `workspace.toml` carries the same value so that it can open the
ledger. On 2026-12-21 the ledger had about $207 unspent, and the Hanoi study could
still need at most $66 of that.

The shared ledger stops every run that uses it when one request's charge is unknown,
which a timeout or a failed request causes. The probe's requests therefore carry a
15-minute timeout, and a reply that runs out of output tokens is scored as no answer
instead of blocking ([accounting](../../docs/accounting.md)). A network failure can
still block the ledger. The probe starts only when no Hanoi session has a request in
flight.

The ledger blocked on 2026-12-21 at 21:14 Pacific, before the probe had sent anything.
OpenAI refused a visual Hanoi request with HTTP 429 because the project had reached
its enforced spend limit, and the ledger recorded that request's $0.17 reservation as
uncertain. The probe uses the same project. The user raised the limit and confirmed
from OpenAI's usage page that the refused request cost nothing, and the ledger was
reconciled at $0.00 that night.

## Reproduce or inspect

The image library comes with an extra, and a linked worktree must point its
`artifacts` at the primary worktree's before any command opens the ledger
([accounting](../../docs/accounting.md)).

```powershell
uv sync --extra providers --extra tool-assisted-perception
uv run python -m unittest discover -s tests/experiments/tool_assisted_perception -t .
uv run python -m tool_assisted_perception.pointing_probe
uv run python -m tool_assisted_perception.pointing_probe --dry-run
```

The first probe command prints the plan and the second walks every trial offline
with a stand-in that reads the answer key. Both were exercised on 2026-12-21, as were
the tests. `--make-images` rewrites the development images, and `--live
--confirm-live-spend --max-spend-usd 15.00` runs the probe from a clean, committed
checkout. The live command ran once, on 2026-12-21. A new run sends new requests and
may not return the same answers.

## Next useful step

The user chooses what to test next. The first probe leaves two things open: what kind
of image, if any, is hard for these models to read without tools, and whether the
pointing target should be hardened or replaced.
