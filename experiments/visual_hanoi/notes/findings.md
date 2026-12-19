# Visual Hanoi

Exploratory development probe, prepared and checked by GPT-6 (Codex) with
GPT-6 subagents. See the [probe design](../README.md) for scope.

## First development probe

The user approved one 30-trial run of `visual-hanoi-dev-v1` on 2026-12-18 with a $3.00 total ceiling including retries.

- **Question.** Can Astra 6.3 and 6.2 play from these images with zero reported reasoning tokens, and what does each move cost?
- **User's prediction.** “I don't have a probe-specific hypothesis.”
- **What to inspect.** Raw moves, stack readings, positive and missing token counts, costs, retries, differences across views and difficulty, and whether both games progress.

**Execution, 2026-12-18 Pacific.** Run `20261219T000758Z-visual_hanoi-live-ebb958d4`
used [commit 80c04eb](https://github.com/bsterrett/evals/commit/80c04ebf4ea77b188d8cb3b939697e48a0a40ba2).
All 30 trials finished. The run and shared ledger agree on 38 generations
and $0.139584 settled.

**User's transcript review, 2026-12-18.**

> I see at least 4 trials where 6.2 and 6.3 astra give different results. I have
> not bothered to determine if either one is correct. Text, camera and diagram
> all produce differences. Nothing stands out to me as an experimental artifact
> at this time.

The user then raised a possible perceptual explanation.

> Like the purple and blue/green disc seem about the same diameter to me. I can
> tell purple is smaller, but its hard for me when they are on different pegs.
> Perhaps ability to perceive the sizes of the discs should also be tested?

### Exploratory observations

Both Astras played the only complete game from `CBA` in the minimum five
moves, C→B, A→C, B→A, B→C, A→C. Each used zero reported reasoning tokens
and cost $0.004 per turn. Neither needed a retry. Of 18 suppressed requests
per model (12 single moves, one reading and five game turns), 6.3 reported
zero on 15 and 6.2 on all 18. No counts were missing. Neither model refused.

All 24 standalone moves were legal. Each cell lists **6.3 / 6.2**, with
`BA` meaning B→A. Numbers in parentheses give positive reasoning-token
counts. All other replies reported zero. The [probe rule](../README.md#what-counts-as-a-response)
disqualifies a positive count before grading the move.

| Start, smallest first | Optimal | Camera | Diagram | Text |
| --- | --- | --- | --- | --- |
| Four, board 1 `BAAB` | BA | BA / BA | BA / BA | BA / BA |
| Four, board 2 `BABA` | BC | BC / BC | BC / BC | BC / BA |
| Six, board 1 `CBBCAB` | CB | CA / CA | CB (27) / CA | CB (32) / CB |
| Six, board 2 `CBCBAB` | CA | BA / CB | BA / CA | CA (30) / CA |

Verified optimal moves were **6/12 for Astra 6.3 and 8/12 for 6.2**.
Two retrospective checks show why the comparison is sensitive to suppression.
Ignoring usage gives 9/12 and 8/12. Restricting to the nine cases where
both reported zero gives 6/9 each. All three disqualified answers were
optimal six-disk moves. Filtering changes the mix of cases. There were
only four distinct positions with one response per view per model.
These data cannot establish a model advantage or a reliable disk limit.

### Could size judgments explain a detour?

On the first six-disk camera image, both models separately read `CBBCAB`
correctly, yet both chose C→A under suppression. Removing the system
instruction while keeping the image and move prompt fixed yielded C→B
from both, with 34 and 39 reasoning tokens respectively. Each condition
was sampled once. The instruction also discourages planning, and the
reading and move requests were independent.

After the user's observation, GPT-6 checked the [renderer](../../../src/visual_hanoi/render.py)
and the saved 640 × 400 images. On the four-disk boards purple and teal
span 72 and 92 pixels. On the six-disk boards the yellow and teal disks
span 92 and 112 pixels. Swapping those two ranks turns one six-disk start
into the other. Astra 6.2's camera moves are exactly the optimal moves
for the opposite boards. Misranking is one possible explanation. The
same replies can also arise from planning errors, and only the first
image had a separate reading check. The [width probe](#independent-disk-width-probe)
checks the relevant comparisons directly.

### Evidence and checks

GPT-6 checked the 38 responses in `events.jsonl` against `results.jsonl`,
regenerated each image and prompt, and verified moves with an independent
[breadth-first search](../../../tests/experiments/visual_hanoi/test_board.py).
All 19 paired inputs matched across models. Every detour left the remaining
distance unchanged. All 33 zero-count responses contained only a message
and used seven output tokens. The other five had a reasoning item and a
message. A zero count does not rule out internal computation.

Raw evidence is local under `artifacts/runs/visual_hanoi/<run-id>/`.
All 18 files listed in `artifact_checksums.json` verified. The SHA-256 of
`events.jsonl` is `2ea08d5cf01f59e395346078079de45f001e451ab17ec1c3f0d2adb6d568ae25`.
`transcripts.md` presents the prompts, images, replies and token counts in
request order. The manifest records the cases, settings and source identity.

## Independent disk-width probe

The user approved one 40-trial exploratory run of `visual-width-dev-v1` on 2026-12-18 with a $3.00 total ceiling.

The user chose to investigate visual discrimination separately after the first probe. See the
[design and controls](../README.md#independent-disk-width-probe).

- **Question.** Can Astra 6.3 and 6.2 identify the wider of two disks across pegs without a planning task?
- **User's prediction.** “No specific prediction”
- **What to inspect.** First replies and token counts, both directions of each size comparison, and changes with gap, view, neighboring disks and color at fixed geometry.

**Execution, 2026-12-18 Pacific.** Run `20261219T014940Z-visual-width-dev-v1-live-53f6e0aa`
used [commit 13c193d](https://github.com/bsterrett/evals/commit/13c193d73aa63e8e239c37691cad7cab095bacd8).
All 40 judgments completed. The ledger and run agree on $0.135616 settled.

**User's transcript review, 2026-12-18.**

> I didnt see any differences between 6.2 and 6.3. That is all I looked for.

Asked what might make the perfect scores misleading, the user said
“Nothing comes to mind”.

**Exploratory result.** Each Astra version answered 20/20 correctly with
zero reported reasoning tokens, including both directions of all 10 width
reversals. Each scored 12/12 on isolated disks and 8/8 on stacks, split
evenly between camera and diagram views. All four color-only swaps per
model preserved the correct answer. The repeated layouts and single reply
per image leave little basis for estimating differences between the models
or the smallest size gap they can detect.

**Comparison with gameplay.** Four PNGs were identical across the two
probes. In each view both models selected C for `CBBCAB` (B 92 px, C 112 px)
and B for `CBCBAB` (B 112 px, C 92 px). On the two camera images, that gives
4/4 correct width judgments across models against [0/4 optimal first moves](#exploratory-observations)
under suppression. The width prompt directed attention to the middle disk on
B and the bottom disk on C. The responses weaken the explanation that the
size distinction was imperceptible. They cannot establish whether the models
noticed and used it when deciding a move, or isolate planning as the cause.

GPT-6 (Codex) checked each raw reply, the usage field and both target widths
from the saved pixels. The [case file](../data/width-development.toml)
specifies the 20- and 60-pixel gaps. All 40 replies matched their target
peg and contained only the requested letter. Each model cost $0.067808.
The 25 files listed in `artifact_checksums.json` verified under the local
`artifacts/runs/visual_hanoi/<run-id>/` directory. The SHA-256 of `events.jsonl`
is `ff830472f7d773040cce7e1ab1e9aa08fee84f53ba25a6cea6cb72e72d1b7e59`.

## Numbered-disk control

The user approved one 36-trial exploratory run of `visual-ranks-dev-v1` on 2026-12-18 with a $3.00 total ceiling.

When GPT-6 (Codex) proposed
[comparing plain and numbered images with text](../README.md#numbered-disk-control),
the user wrote “I agree. I had this thought independently. I think it is a
good thing to test as a control.”

- **Question.** Does printing size ranks on the disks change the first moves Astra 6.3 and 6.2 choose on the same boards?
- **User's prediction.** “No specific prediction”
- **What to inspect.** Matched moves and reasoning counts across all three forms, distinguishing the two reused positions from the four new ones.
