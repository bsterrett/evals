# Review of the staged tool-use design

Scope: the discussion on 2026-12-21 that turned the user's design notes into the
current [experiment design](../README.md). It records the design as the user wrote
it, the critique, the user's replies, two reviews by an Astra model and the points
that are still weak or unchecked. No probe has run. The README holds the current
design and the tasks; this note holds the reasons.

Claude Fable 5.2 (Claude Code) wrote the critique, the assessment and the
recommendation. The design under review and the replies quoted below are the user's.
The [two reviews](#reviews-by-an-astra-model) are an Astra model's, relayed by the
user. Its version and tool were not stated.

## The design under review

From the user's
[design notes](https://docs.google.com/document/d/1v4xE7Oi6Ce4favmyJZEfcWKSZaWJEIDxnWSW7J_F0X4/edit?tab=t.0),
read on 2026-12-21.

- **Motivation.** Demonstrations of Astra 6.3 that look like a large step over Astra
  6.2. Some show annotated video: a passcode read from thumb movement behind a phone,
  with a partial wireframe on the phone and thumb, and wireframes from one person's
  eyes to where they look on another person. "I suspect, but have not confirmed, that
  some kind of tool use is happening in these demos as well."
- **Question.** "does Astra 6.3's uplift in perceptual ability come from better tool
  use in addition to better perception, and to what extent does each contribute?"
- **Procedure.** Pick a perceptual problem with an input artifact. Have Astra 6.3
  solve it by reasoning alone. Then let it propose tools that either solve the problem
  or reduce its difficulty. Let it build each one. Measure the solve rate of tools that
  solve directly. For tools that reduce difficulty, produce an augmented artifact, such
  as an annotated video, and have Astra 6.3 solve from that.
- **Swaps.** Repeat with other models in each stage, "for a full cross of all their
  capabilities": one model builds another's proposals, one model uses another's
  augmented artifacts.
- **Aim.** Compare which skills add up to perceptual ability in each model, and find
  "where a small improvement in a specific skill might improve the model's overall
  capability the most".

## Critique

The question is sharper than the visual Hanoi one, and swapping models between stages
is the right kind of design for it. The problems below are in order of importance.
Items 1 and 8 rest on sources read that day. The rest is reasoning about the design.

1. **Nothing yet shows an uplift to split up.** In the
   [visual Hanoi notes](https://github.com/bsterrett/evals/blob/codex/visual-hanoi/experiments/visual_hanoi/notes/findings.md)
   the two Astras look alike without tools or reported reasoning: 20/20 each on disk
   width judgments, and a first-move lead for 6.3 at three to five disks that reversed
   at six and seven. The demonstrations are a vendor's best cases. The design needs a
   task where 6.3 beats 6.2 end to end, with room above and below.
2. **A smaller comparison answers the headline question.** Run both Astras with tools
   withheld and with tools allowed in one free session. If the gap between the models
   grows when tools are allowed, the growth is the part that depends on tools. The
   split into stages is worth its cost only then. The free session also shows what the
   handoffs between stages cost, because staging removes the loop in which a model
   looks at its tool's output and revises. The
   [API facts](../README.md#what-the-api-gives-each-model) read afterward, and the
   reviews below, turned this two-by-two into the
   [conditions](../README.md#conditions) in the README.
3. **The builder can leak the answer.** A builder that sees the test item can solve
   it and write the answer into the annotation, and the "use" stage then measures
   nothing. Tools should be proposed and built on development items, frozen, and run
   mechanically on held-out items.
4. **"How much each contributes" may have no single answer.** Success needs every
   stage, and a model will propose tools for its own blind spots, so the stages
   interact. What to report should be fixed first: swap one role at a time starting
   from all-6.2 and again from all-6.3, and report both with their difference.
5. **One build is one sample.** A hundred trials on one built tool give a sample of one
   for the builder. Each combination of roles needs several independent builds, with
   trials grouped under their build.
6. **The full cross is very large.** With M models there are M³ role assignments, times
   proposals, times builds. A build is an agent session costing dollars, where a Hanoi
   request cost $0.004. Starting with Astra 6.3 and 6.2 gives 8 combinations. Other
   vendors add differences in harness and image handling and answer a different
   question.
7. **Reference conditions are missing.** An annotation drawn from ground truth shows
   how well each model uses a perfect one. A reference tool built from each proposal
   separates proposing from building. The aim about a small improvement in one skill
   needs graded conditions like these, because a swap replaces a whole model.
8. **The baseline is not pure perception.** Solving "just using reasoning" mixes what
   the model sees in one pass with reasoning over it. Providers also sample and shrink
   video differently, so every model should get the same frames. Whether a tool was
   available is enforceable through the API, unlike the reasoning suppression that was
   hard in Hanoi.

Smaller points:

- **Toolbox.** Pretrained pose and gaze estimators would do much of the seeing. The
  allowed set must be fixed and equal for all models. Downloading models needs the
  user's approval.
- **Choice of proposal.** Score each model's own first choice, not the best of several.
- **Timing.** Interleave conditions in time, given the
  [timing pattern](https://github.com/bsterrett/evals/blob/codex/visual-hanoi/experiments/visual_hanoi/notes/timing.md)
  in the Hanoi responses.
- **Ground truth.** Gaze needs synthetic or instrumented video. A passcode task should
  use synthetic scenes or throwaway codes, and a working tool of that kind should stay
  out of the public repository.

## The user's replies

- On the critique: "I like all of your feedback, I think it is valuable." The user did
  not go through the items one by one.
- Asked which carries more of the uplift, tool use or native perception: "Tool use".
- Asked why: "Part of it is the existing results from ToH - 6.3 doesn't seem to have
  significant uplift over 6.2. Another part is that it just seemed like a better
  explanation of what I was seeing in the demos - like if Astra could solve the
  passcode demo without drawing wireframes then the wireframes are just performative
  in the demo and perhaps that actually reduces the impressiveness."
- On tasks, the user proposed "the spinning dancer, or some analogous spinning thing",
  with "magnitude of spin direction ambiguity as an independent variable", varied
  through "radius of spinning object, distance of viewer to spinning object,
  perturbations in camera position, within a video or over videos". The second was a
  shell game: "we could make a video where the motion exceeds what is clearly visible
  and some post-processing becomes helpful or even required." Both would be made in
  Blender.
- The user chose to run this as its own experiment and adopted the suggested name.

## Assessment of the prediction

Fable leans the same way, weakly. The Hanoi result is weak support, because seeing was
not the bottleneck there. The demonstration tasks are geometry problems that are easy
to compute from tracked points and hard to read off raw frames.

Three gaps in the prediction as stated:

1. **Tools helping is different from tools being 6.3's advantage.** If 6.2 builds the
   same wireframes and gains as much, tools matter but the uplift lies elsewhere. The
   prediction holds only if the gap between the models is larger with tools.
2. **Reasoning is a third candidate.** More reasoning over the frames is neither a
   tool nor seeing in one pass. With tools withheld it counts on the perception side.
3. **It has no size yet.** In visual Hanoi the user used 20 percentage points. A
   matching statement would be that the gap grows by at least that much with tools,
   and that equal gaps would count against the prediction.

On the wireframes, the user's reasoning offers two readings: the model needed them, or
they are for show. The [video guide](../README.md#what-the-api-gives-each-model)
suggests a third. In its tennis example the overlay is drawn from the model's saved
answer. An overlay can be a display of the output without being either an input the
model used or decoration.

## Recommendation for the first probe

Superseded the same day. After the [first review](#first-review), Fable recommends the
pointing target with and without code. The original text follows.

This is a recommendation, not a decision. Start with rotation direction, frames only,
on both Astras, to find where accuracy falls off as perspective weakens. It is the
user's task, its difficulty setting is a physical quantity, and a tool has an obvious
job at the weak end. Add the pointing target second. The main alternative is the
pointing target first: it is cheapest, needs no video, and gives both models the same
access at every level.

## Weak points and unchecked claims

A reviewer could most usefully test these.

- **The frames-only level has a free setting.** How many frames it gets, and which,
  sets its score. Starving it would create a tool gap by construction. Sweeping the
  number of frames is one way to handle it. Matching the tokens the reading tool
  actually used, which this note first offered, is not: the reviewer pointed out that
  a model's token use depends on its own strategy. The README now sets budgets in
  advance and compares even spacing with a reference selection.
- **Deferring the stages is the agent's proposal.** The user's interest is the full
  cross. The argument for waiting is cost and the number of free choices, not that the
  cross is uninformative.
- **Rotation direction may not measure seeing.** Models may fail the clearest version
  because they mishandle frame order or the meaning of "clockwise". The probe would
  show this, and the task would then need a different question format.
- **No model behavior has been observed here.** That a tool can measure a size or
  speed difference of a few percent, and that a model cannot see it, are expectations.
- **Cost rests on one example** in the video guide. Reasoning tokens at $40 per million
  may dominate and are not estimated.
- **Not checked in the API docs** when this was written: whether Astra 6.2 can receive
  images from a function tool, what the code interpreter and hosted shell can do with
  a video file, which packages they offer, and whether the two models limit image
  size differently. Most of this was read later the same day, and a smoke check
  exercised the code sandbox on both models. See
  [what the API gives each model](../README.md#what-the-api-gives-each-model). The
  hosted shell and the available packages remain unchecked.
- **The demonstrations were not viewed.** Their description is the user's.
- **The Hanoi numbers come from the committed notes** at `4d3d7b6` on
  `codex/visual-hanoi`. The raw responses were not re-read.
- **The user's camera-movement setting was not assessed** beyond noting that movement
  within a video adds parallax, which is a further cue to direction.

## Reviews by an Astra model

The user asked an Astra model to review the README and this note, and relayed two
reviews on 2026-12-21. Fable read the sources behind their factual claims except
where noted. The README reflects everything listed as adopted.

### First review

Adopted:

- **A stronger test of the prediction.** Fable's criterion, that the gap between the
  models grows with tools, tests whether tools contribute. The user predicted that
  they account for most of the advantage. The reviewer set out the three claims now
  in the README, and the name "unaided visual problem solving" for the tool-free
  condition.
- **Evidence apart from processing.** Fable's access levels changed what a model could
  look at and what it could compute at once. The same images with and without code
  is the clean comparison.
- **The first probe.** The pointing target with and without code, in place of rotation
  with frames only, which would have calibrated a task without touching the question.
- **Controls.** The same frames in reverse order as a pair with the opposite answer. A
  reference algorithm that must recover the answer from the delivered pixels: a rotor
  with three identical blades that advances 60 degrees per frame looks the same
  turning either way. A stationary camera at first.
- **Stage swaps.** Programs that output an answer analysed apart from those that
  produce an image. The identical saved artifact for both readers. Annotations with
  graded errors, including a misleading one, to see how sensitive a model is to a
  small change in one stage and whether it trusts a wrong tool.
- **Tool choice as an outcome.** Astra 6.3 may be better at recognizing when its own
  seeing is not enough.
- **A softer precondition.** Cheap checks of single stages need not wait for an
  end-to-end gap, since equal totals can hide differences that cancel.

Fable's additions in reply:

- Shares of a gap in percentage points distort near 0% and 100% and are meaningless
  when the tool-free gap is near zero. Compare the setting at which each model
  reaches a fixed accuracy, and report no shares from a probe.
- Equal access to the code sandbox was not established by the docs. The
  [smoke check](../README.md#smoke-check-of-the-code-sandbox) then showed it.
- Compare by what was offered, not by what was used.
- Trusting a misleading annotation is an error only when the image visibly
  contradicts it.

### Second review

The second review started from the fact that Astra 6.3 reads video only through
`video_read`. Adopted:

- **Three sources on video.** Understanding the images, choosing which to look at, and
  a video representation that encodes frames together. The README adds computing with
  code as a fourth.
- **A common reader.** A function tool of ours for both models, with the native
  reader as a further condition for Astra 6.3, no code at first and silent video.
- **The selection swap.** Client mode saves every frame a model requests, so one model
  can choose the frames and another interpret them. This applies the user's stage
  swap without any tool building.
- **Frame budgets.** Even spacing, model selection and a reference selection at
  several budgets, with the frames needed to reach a given accuracy as a measure of
  efficiency.
- **Code as a separate variable**, first limited to images the model already has.
- **Limits on what can be learned.** How much `video_read` contributed to the public
  demonstrations cannot be established from outside.

This changed the approach. Video became a track of its own and the main line toward
the demonstrations. The stage swap applies first to frame selection, and the build
swap moved later.

Fable's additions in reply:

- **The task must leave room for selection.** On a clip where any evenly spaced frames
  suffice, choosing cannot help. The video task needs a setting where even spacing
  fails and a reference selection succeeds at the same budget, which is why a
  calibration step comes before the reader comparisons.
- **Equal budgets for selectors.** Otherwise asking for more frames looks like choosing
  better ones.
- **Crops can leak the selector's answer** to the interpreter, as a builder can leak it
  into an annotation. The first selection swap allows moments and frame rates only.
- **The native reader is a bundle.** Against the common reader it differs in joint
  frame encoding and in familiarity: Astra 6.3 was presumably trained on that tool's
  interface and neither model on ours. The reviewer's worked split of a 25-point
  advantage into three parts also inherits the weakness of shares.
- **Order.** The still-image probe first because it can run now. The video track needs
  its tools built.

Sources behind the second review:

- OpenAI's announcement and the Android Authority interview: read by Fable, and they
  say what the reviewer reports.
- The gaze demonstration's prompt: not read by Fable. The linked mirror was behind a
  bot check.
- Not exercised by anyone: a function tool returning images to Astra 6.2, the
  `video_read` client loop, and `video_read` together with the code tool.

## Sources read

- The user's design notes (Google Doc), 2026-12-21.
- OpenAI model pages for GPT-6.3 Astra and GPT-6.2 Astra, the guides for video
  understanding, function calling, Code Interpreter and images, the pricing page and
  the GPT-6.3 Astra announcement, 2026-12-21, read as page text in a browser.
- Android Authority's interview on the phone PIN demonstration, 2026-12-21.
- `experiments/visual_hanoi/README.md`, `notes/findings.md` and
  `docs/research/visual-hanoi.md` on `codex/visual-hanoi` at `4d3d7b6`, in part.
