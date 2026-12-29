# Visual Hanoi

Development probes and registered comparisons, prepared and checked by
GPT-6 (Codex) with GPT-6 subagents. See the [study design](../README.md)
for scope and the [grayscale and brightness comparison](#grayscale-and-brightness-order)
for the latest first-move evidence.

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

**Execution, 2026-12-18 Pacific.** Run `20261219T024843Z-visual-ranks-dev-v1-live-83fdd2db`
used [commit 63aa9dc](https://github.com/bsterrett/evals/commit/63aa9dc56332594eec50926b20d6eeabd0fabe3f).
All 36 requests completed. The run and ledger agree on $0.142640 settled.

**User's transcript review, 2026-12-18.**

> I notice that there is clearly a difference in results between 6.3 and 6.2
> in terms of the moves they choose. But 6.3 seems to reason most of the
> time. If 6.3 is outperforming 6.2 but also reasoning while 6.2 is not, it
> doesn't really tell us anything. I think we might need to revise our
> treatment for reasoning. Perhaps change the prompt. Or something else.

**Exploratory result.** Under the same low-effort suppression instruction,
Astra 6.3 reported reasoning on 16/18 requests and 6.2 on 0/18. Ignoring
that requirement, 6.3 chose 15/18 optimal moves and 6.2 chose 1/18. All 36
moves were legal. The [probe rule](../README.md#numbered-disk-control)
credits only optimal moves with zero reported reasoning, giving 0/18 and
1/18 respectively. This measures compliance and performance together.
Only two requests per model were directly comparable at zero, both numbered.
Both chose the same detour in each case. The comparison of capabilities
without reported reasoning remains unresolved.

Each cell lists **6.3 / 6.2**. `CB` means C→B. Parentheses give positive
reasoning-token counts. Unmarked replies reported zero. The first two
positions came from the first probe. The other four were new.

| Start, smallest first | Optimal | Plain | Numbered | Text |
| --- | --- | --- | --- | --- |
| `CBBCAB` | CB | CB (32) / CB | CA / CA | CB (32) / CA |
| `CBCBAB` | CA | CA (31) / CB | CA (31) / CB | CA (30) / BA |
| `BAABCB` | AC | AC (52) / BC | BA / BA | BA (28) / BC |
| `BABACB` | BA | BA (48) / AC | BA (29) / BC | BA (36) / AC |
| `ABCACA` | AB | AB (33) / BC | AB (30) / BC | AB (30) / AC |
| `ABCCAA` | BC | BC (34) / AB | BC (29) / AC | BC (29) / AB |

**Labels and uncertainty.** The only two 6.3 moves that changed between
plain and numbered images went from optimal with reasoning to a detour
without it. No board had two zero-count image responses from 6.3. For 6.2,
four moves changed, with one loss and no gains. Even on the identical text
and system prompts for the two reused states, 6.2 changed both previously
optimal answers to detours while reporting zero throughout. The earlier
camera prompts differed by a sentence about ranks. One draw per condition
on six selected boards cannot establish that labels hurt, or that reasoning
caused the raw advantage. Selecting only compliant draws also changes the
mix of boards and representations.

GPT-6 (Codex) regenerated the prompts and images, verified all 18 matched
input pairs, and checked optimal moves against the [independent graph
search](../../../tests/experiments/visual_hanoi/test_board.py). All 16
positive counts coincided with a reasoning item in the API response.
All 20 zero-count replies contained only a message. The counters measure
reported tokens, leaving internal computation unobserved.

The 17 files listed in `artifact_checksums.json` verified under the local
`artifacts/runs/visual_hanoi/<run-id>/` directory. The SHA-256 of `events.jsonl`
is `0fb8292f857c2a58ba28b2afd9c846dc30f741debd9be8e5f21c73cb4f42ec01`.

## Suppression calibration

The user approved one 144-request run of `visual-suppression-v1` on 2026-12-18 with a $3.00 total ceiling.

For this [prospective comparison](../protocols/suppression-v1.md), the user
[quadrupled the size and chose an absolute minimum](../../../docs/user-policy.md#suppression-before-comparisons-with-reasoning-enabled)
because “I want to be able to more effectively suppress tokens and small
improvements wouldn't help except perhaps to tell us we are going in a
potentially useful direction.”

- **Question.** Can one instruction elicit usable first replies from both Astra versions on at least 12 of the same 24 boards?
- **User's prediction.** “no specific prediction”
- **What to inspect.** Joint and individual coverage, format and reasoning failures, and whether a gain in coverage comes with poorer moves.

**Execution, 2026-12-18 Pacific.** Run `20261219T071024Z-visual-suppression-v1-live-a66525b7`
used [commit e9b1eaa](https://github.com/bsterrett/evals/commit/e9b1eaa162a25c27dab2431006e874b7b610a5f9).
All 144 requests completed. The run and ledger agree on $0.667360 settled.

**User's transcript review, 2026-12-19.**

> The explicit version clearly had better performance. The short version
> was also clearly a regression - 6.2 started reasoning more frequently there.

The user singled out “Do not plan, do not verify, do not reconsider”.

> Fundamentally, I think we *want* the models to plan in this eval. A plan is
> the output. These words might help the model use fewer / no reasoning tokens,
> but I wouldn't be surprised if they compromise performance in some way as well.

### Which prompts qualified?

**Only explicit met the 12/24 cutoff.** The [registered rule](../protocols/suppression-v1.md#decision)
counts a board if both models return one correctly formatted move between
distinct pegs with zero reported reasoning tokens. All 144 replies met the
format requirement and had complete usage. There were no refusals. Each
model saw the same 24 unnumbered six-disk camera images under each prompt.

| Instruction | 6.3 usable | 6.2 usable | Both usable | Gained / lost vs. current |
| --- | ---: | ---: | ---: | ---: |
| Current | 11/24 | 23/24 | 11/24 | — |
| Explicit | 20/24 | 24/24 | 20/24 | 11 / 2 |
| Short | 2/24 | 14/24 | 1/24 | 1 / 11 |

The explicit prompt retained nine jointly usable boards from current and
added eleven. Short retained none. Its sole jointly usable board was 15.
The gain with explicit came mainly from 6.3, which used reasoning on four
boards instead of thirteen. With short, 6.2 used reasoning on ten instead
of one. The two illegal moves were both B→C on board 02 (`ACBAAB`), 6.3
under explicit and 6.2 under short. Requiring legality as well would change
explicit to 19/24. No model gave a constant move.

### Move quality

An optimal move reduced the exact distance to C by one. The first two
columns below count all replies. The final two use the subset of boards
where **both** models complied under that instruction.

| Instruction | 6.3 optimal | 6.2 optimal | 6.3 on joint subset | 6.2 on joint subset |
| --- | ---: | ---: | ---: | ---: |
| Current | 14/24 | 7/24 | 2/11 | 3/11 |
| Explicit | 8/24 | 8/24 | 4/20 | 8/20 |
| Short | 21/24 | 16/24 | 0/1 | 1/1 |

On explicit's 20 jointly usable boards, only 6.3 was optimal on three,
only 6.2 on seven, both on one and neither on nine. Every board had three
legal options and one optimum. These counts provide little basis for a
model ranking. The eligible boards differ by prompt. In particular, all
four boards excluded under explicit (03, 08, 09, 13) had C→B as the
optimal move, and 6.3 chose it with positive reasoning counts each time.

**Exploratory checks after review.** Across the 144 replies, 48/50 with
positive reasoning counts were optimal, compared with 26/94 with zero.
Under explicit, each model's 8/24 raw score equals the expected count for
uniform choice among legal moves. This does not establish guessing.

On the 11 boards where 6.3 reported
reasoning under current and zero under explicit (02, 04, 07, 15, 16, 18,
19, 20, 22, 23, 24), its optimal count went from 10 to 1. Among the nine
where it reported zero under both, it went from 2 to 3. Token use was
not randomized, and the same boards recur. These subsets cannot identify
the effect of reasoning.

**Limit on interpretation.** Both current and explicit already prohibit
planning, verification and reconsideration. Explicit appends a zero-token
rule and permission to guess. Short replaces the whole instruction.
No contrast isolates the planning prohibition. The prompt asks for one
move, so even an optimal answer cannot show that a full plan was formed.
The calibration selects explicit for first-reply coverage on this panel.
Whether its wording depresses move quality independently of token use
remains open.

### Calibration evidence

GPT-6 (Codex) and GPT-6 subagents inspected the saved calls. Regenerating
the [schedule and coverage](../../../src/visual_hanoi/suppression.py)
reproduced the inputs and `coverage.json`. Every board had the same PNG
and user prompt across its six calls. The [independent graph search](../../../tests/experiments/visual_hanoi/test_board.py)
verified the moves against the 729 six-disk positions. All 50 positive
counts coincided with a reasoning item. All 94 zero-count replies contained
only a message. The provider's count cannot establish how much internal
computation occurred.

The 30 files listed in `artifact_checksums.json` verified under the local
`artifacts/runs/visual_hanoi/<run-id>/` directory. The SHA-256 of `events.jsonl`
is `6b7b832c5c6e33a4868eb985a85dae71bdfaaf17004b89f04fb6578875a40f20`.

## Planning language and guessing

The user approved one 1,440-request run of `visual-factorial-v1` on 2026-12-19 with a $12.00 total ceiling.

For this [preregistered comparison](../protocols/factorial-v1.md), the
user raised the [concern about prohibiting planning](#suppression-calibration)
and supplied the independent Fable proposals for the
[combined prompt bank](../README.md#review-of-the-prompt-candidates).

- **Question.** If the prompt prohibits only writing out plans and checks,
  or omits those prohibitions, will both Astras give more optimal first
  moves with zero reported reasoning tokens?
- **User's prediction.** “I expect that Astra's performance will improve,
  even in cases where there are no thinking tokens, across both 6.2 and 6.3.
  It might improve more in 6.3 than it does in 6.2.”
- **Meaningful gain.** “a 20% jump would be meaningful to me.” The question
  used an absolute change in percentage points. The protocol interprets the
  answer as 20 points on each model's rate across assigned requests.

**Execution, 2026-12-19 Pacific.** Run `20261219T210333Z-visual-factorial-v1-live-8377a32a`
used [commit efba5e4](https://github.com/bsterrett/evals/commit/efba5e42e5c6d7732f1ae27eac4331bd117021f8).
All 1,440 scheduled requests completed. The run log and shared ledger
agree on $6.713480 settled. The saved prompts, images, model settings and
order matched the reviewed offline schedule for every request.

The raw transcripts and images are local to
`artifacts/runs/visual_hanoi/<run-id>/`. All 54 files in
`artifact_checksums.json` verified. The SHA-256 of `events.jsonl` is
`0b0edb8e82c4300a4e4f12d5236c9ea8aeb1f3b5cfb72c68c9d92b8e25370f59`.

**User's transcript review, 2026-12-19.**

> I flipped through a lot of boards and didn't see any reasoning from 6.2.
> That's good. I am still seeing a decently high incidence rate of 6.3
> engaging in reasoning.
>
> It seems like Fable's prompts were the most successful at suppressing
> thinking, both for 6.3 and 6.2.
>
> I haven't checked which model is producing more optimal moves than the
> other. But I can tell there is a noticeable amount of disagreement.

Asked what could make the apparent suppression advantage misleading, the
user answered “Nothing comes to mind”.

### Did the planning ban cost optimal moves?

**The predicted improvement on both versions was not established.** A
success required an optimal first move with zero reported reasoning tokens.
The six core prompts crossed three treatments of the planning language
with two settings of the invitation to guess. The last column tests the
average of the four relaxed prompts against the two original bans, pairing
the measurements by board.

| Astra | Original ban | Ban writing only | Omit three bans | Relaxed, combined | Gain | One-sided p |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6.3 | 28/96 | 38/96 | 31/96 | 69/192 | +6.77 points | 0.151 |
| 6.2 | 29/96 | 31/96 | 29/96 | 60/192 | +1.04 points | 0.484 |

Both gains were positive. The 6.3 gain exceeded the 6.2 gain by 5.73
points, in the direction the user suggested. Neither version met the
20-point target or the 0.05 evidence threshold. The joint p-value was
0.484. The difference between versions is descriptive. Smaller effects
remain possible.

On 6.3, the number of zero-count replies went from 76/96 to 178/192,
while optimal moves regardless of token use went from 46/96 to 80/192.
The higher combined score therefore coexisted with a **lower** raw
optimal rate. On boards with zero counts under both compared prompts,
the direction depended on the [guessing sentence](factorial-v1.md#matched-zero-count-replies).
On 6.2 every core reply had zero tokens. Its small change was entirely
in move choice.

### What the disagreements reveal

The [prompt breakdown](factorial-v1.md) shows 34/288 positive counts for
6.3 and 0/288 for 6.2 on the core prompts. All 101 positive counts on 6.2
occurred among the nine exploratory prompts. On 253 core comparisons
where both models gave usable zero-count moves, they disagreed 141 times.
Only 6.3 was optimal in 52 of these, only 6.2 in 37, and neither in 52.

**Exploratory.** `fable_05` explicitly invited planning and checking
without writing. It alone produced legal moves with zero reported
reasoning for both models on all 48 boards. Astra 6.3 made 22 optimal
moves and 6.2 made 17. Under `fable_06`, which explained the study
and scoring, each model reported reasoning on 46/48 boards. Their
raw optimal counts were 46 and 48. Prompt content varied in several
ways, so neither prompt isolates a mechanism.

On `fable_05`, 6.3 moved the smallest disk on 44/48 boards and 6.2 on
43/48. On the 19 boards where a different disk had to move first, each
was optimal only 3 times. Of their 33 disagreements, 24 concerned where
to put the smallest disk. See the [board-level evidence and example](factorial-v1.md#which-disk-moved).
This pattern raises the question of how much of the observed performance
reflects a preference for an always-legal move. It does not reveal how
either model computes its answer.

The complete coverage of `fable_05` makes it a candidate for suppression,
with uncertain transfer to fresh boards or whole games. Selecting it
after inspecting 15 prompts can exaggerate its future performance. The
48 layouts recur across all prompts. These comparisons cannot establish
a reliable disk limit, a version advantage in games, or the absence of
internal computation.

## Repeated width and rank controls

The user approved one 160-request run of `visual-rank-repeat-dev-v1` on 2026-12-19 with a $3.00 total ceiling.

Exploratory [development probe](../README.md#repeated-width-and-rank-controls),
2026-12-19. The user requested “Increase the size differences between
neighboring disks” and another trial with numbers. On repeated requests,
the user wrote “Would repeating some requests to get variation be helpful?
If so, do 160 requests.” This expands this probe to four rounds of the
same 40 inputs on four previously used development boards.

- **Question.** Do wider diameter gaps or printed ranks help each Astra choose when to leave disk 1 in place, relative to its variation on identical inputs?
- **User's conjecture.** “I am wondering if it might reduce the amount of work required for the model to determine the order of the discs based on their size, and increase the amount of leftover cognitive capacity to do the sorting in a single forward pass”
- **What to inspect.** Compare optimal first moves with zero reported reasoning, the frequency of moving disk 1 when it should move or stay put, and disagreement across repeated replies. Check both members of each pair and exact text controls. Report suppression failures separately. Token counts cannot establish the number of forward passes.

**Execution, 2026-12-19 Pacific.** Run `20261220T060948Z-visual-rank-repeat-dev-v1-live-31d46071`
used [commit e804700](https://github.com/bsterrett/evals/commit/e804700751d9898ebcddbc3da258d07bdfc37d49).
The 160 requests completed, with $0.638488 settled in both the log and
the shared ledger. All 40 model, board and representation combinations
had four identical inputs, each submitted in a fresh request. The 22
checksums verified in the local `artifacts/runs/visual_hanoi/<run-id>/`
directory. The SHA-256 of `events.jsonl` is
`33829d43a9d028042f69d44ad350a3eee6e0567fca733de8df36b7a92a886c8c`.

**User's transcript review, 2026-12-20.**

> Both 6.2 and 6.3 have variability within a case. That's interesting to note.
> It makes me think that the current behavio might largely be guessing.
>
> None of the visual representations seemed to eliminate the variability.
> I can't tell if any have noticeably more correct moves.

Asked what could make these boards or repeats misleading about guessing,
the user replied “nothing comes to mind”.

### First moves and repeatability

**Exploratory.** All 160 moves were legal, with no refusals or invalid
formats. The only positive count was 37 for Astra 6.3 on A2, original
widths without ranks, round 4. Its optimal move missed the zero-token
criterion. Each model had 20 inputs repeated four times. Among usable
replies, 6.3 varied its move on 15 inputs and 6.2 on 19. Including the
positive reply changes 6.3 to 16. All five forms showed variation.

Each score counts optimal first moves with zero reported reasoning out
of 16 assigned. Differences count unequal moves out of all usable pairs
of replies to the same input. The six comparisons from four replies
share data. Three usable replies on A2 give only three comparisons.

| Form | 6.3 score | 6.2 score | 6.3 differences | 6.2 differences |
| --- | ---: | ---: | ---: | ---: |
| Original | 1/16 | 5/16 | 10/21 | 14/24 |
| Wider gaps | 7/16 | 5/16 | 9/24 | 13/24 |
| Original with ranks | 0/16 | 7/16 | 10/24 | 15/24 |
| Wider gaps with ranks | 4/16 | 6/16 | 12/24 | 10/24 |
| Exact stacks in text | 4/16 | 5/16 | 12/24 | 17/24 |
| Total | 16/80 | 28/80 | 53/117 | 69/120 |

Pooling the two label settings, widening the diameter step from 20 to
24 pixels changed 6.3's score from 1/32 to 11/32 and 6.2's from 12/32
to 11/32. Eight of the ten extra 6.3 successes came from A2 and B1,
where disk 1 was optimal. Pooling widths, adding ranks changed the scores
from 8/32 to 4/32 and 10/32 to 13/32 respectively. With exact text, 6.3
scored 0/8 and 6.2 scored 2/8 when disk 1 had to stay put.

| Where the optimal move starts | 6.3 moved disk 1 | 6.2 moved disk 1 | 6.3 score | 6.2 score |
| --- | ---: | ---: | ---: | ---: |
| Disk 1 (A2 and B1) | 38/40 | 35/40 | 14/40 | 24/40 |
| Disk 2 (A1 and B2) | 38/40 | 36/40 | 2/40 | 4/40 |

Disk choices include every legal reply. Each model solved both first
moves of a matched pair with zero counts just once in 40 opportunities
(two pairs × five forms × four rounds). For 6.3 it was pair A, wider
gaps, round 2. For 6.2 it was pair B, wider gaps with ranks, round 3.

### Does variation suggest guessing?

**Exploratory interpretation after review.** In 41 of 53 disagreements on
6.3 and 46 of 69 on 6.2, both replies moved disk 1 to different destinations.
Across all replies, each board offered three legal moves, two moving disk 1.
Uniform legal choice would average 53⅓ disk-1 moves in 80 attempts. The
observed counts were 76 and 71. Always moving disk 1 and choosing its
destination uniformly would average 20 optimal moves in 80, since only
half these boards require disk 1. The data suggest a strong disk preference
with uncertain destination choice. They cannot establish random sampling
of destinations or identify an internal strategy.

Within each model and form, compare every usable reply on one member
of a board pair to every usable reply on the other. The buried swap
changed the optimum in every pair. Across the swaps, replies differed in
82/156 comparisons for 6.3 and 83/160 for 6.2. Identical-input repeats
differed in 53/117 and 69/120 respectively. The comparisons overlap.
Only 6.3 showed more disagreement across the swaps than within a board.

**Panel limitation.** The four positions confound disk and destination.
The optimal disk-1 moves always go between A and B. The optimal disk-2
moves always go to C. Always moving disk 1 between A and B would score
40/80 without using any buried ranks. For example, 6.2 gave exactly
the same pooled move counts on A1 and A2 despite their different optima
(9 BA, 8 BC, 3 AC each). The paired successes give little evidence of
reliable adjustment. The 6.3 width difference is worth noting, but exact
text and labels gave no consistent improvement, and even wider disks
left 6.3 moving disk 1 on 30/32 image trials. Whether the width pattern
transfers to other positions or reflects easier size ordering remains
open. Four rounds give repeated draws on just two pairs of boards.

<details>
<summary>All moves in round order and verification</summary>

Disk positions run from smallest to largest. A1 is `BAABCB` (optimal AC),
A2 `BABACB` (BA), B1 `ABCACA` (AB), B2 `ABCCAA` (BC). AC denotes
`MOVE A C`. Counts are zero except the parenthesized count. The
[case file](../data/rank-development.toml) and [schedule](../data/rank-repeat.toml)
identify these as pairs `new-a` and `new-b`.

| Board | Form | 6.3 rounds 1–4 | 6.2 rounds 1–4 |
| --- | --- | --- | --- |
| A1 | `plain` | BA BA BC BC | BC BC BC BA |
| A1 | `wide` | BA AC BA BA | BA BA BA BC |
| A1 | `numbered` | BA BA BC BA | BC BC AC BA |
| A1 | `wide-numbered` | BC BC BC BC | BA BC BA BC |
| A1 | `text` | BA BA BC BA | BA BA AC AC |
| A2 | `plain` | BC BC BC BA(37) | BA BC BC BA |
| A2 | `wide` | BA BA BC BA | BA BC BC BA |
| A2 | `numbered` | BC BC AC BC | BA BA AC BA |
| A2 | `wide-numbered` | BC BC BC BA | BC BC BA BC |
| A2 | `text` | BA BC BC BA | BC BA AC AC |
| B1 | `plain` | AC AC AB AC | AB AB BC AB |
| B1 | `wide` | AB AB AC AB | AB AB AB AC |
| B1 | `numbered` | AC AC AC AC | AB AB AC AB |
| B1 | `wide-numbered` | AC AC AB AB | AB AB AB AB |
| B1 | `text` | BC AC AB AB | AB BC AB AC |
| B2 | `plain` | AB AB AB AC | AB AC AC AB |
| B2 | `wide` | AB AB AB AB | AC AB AB AB |
| B2 | `numbered` | AC AB AB AC | AB AB AC AC |
| B2 | `wide-numbered` | BC AC AB AC | AB AB BC AB |
| B2 | `text` | AC AC AC AC | AB AC AB AB |

The [repeat summary](../../../src/visual_hanoi/rank_repeat.py)
reproduced all 40 groups in `repeats.json`. A separate check using the
raw replies and a reverse breadth-first search of 729 six-disk positions
agreed. All 159 zero-count responses contained only a message. The
positive response contained a reasoning item followed by a message.

</details>

## Color and disk count

The user approved one 224-request run of `visual-color-count-dev-v1` on 2026-12-20 with a $3.00 total ceiling.

The user chose four repetitions of all 56 model and image combinations
for this expanded [development probe](../README.md#color-and-disk-count),
2026-12-20. The two comparisons are exploratory.

- **Question.** Does changing disk colors or showing grayscale disks change disk-1 choice? Does the model move disk 1 more often as the board grows when another disk should move?
- **User's predictions.** “I expect color to be unimportant because none of the other visual variations were significant. But it remains untested and I want to be thorough.” “I expect smallest disk to be guessed more frequently with more disks to sort.” The earlier visual comparisons were descriptive, with no significance test.
- **What to inspect.** Compare the three palettes on the same positions and the four disk counts within each series, separating cases where disk 1 should move or stay. Track zero-count eligibility, legal choices and optimality. The user wrote “I think a 20 percentage point difference in first disk selection would be meaningful.”

**Execution, 2026-12-20 Pacific.** Run `20261220T182522Z-visual-color-count-dev-v1-live-2b9611b5`
used [commit d790b47](https://github.com/bsterrett/evals/commit/d790b4759196320edb7c797828e8be8b250d451d).
All 224 requests completed and matched the offline schedule, with $1.001552
settled in both the event log and shared ledger. The 34 checksums verified
under the local `artifacts/runs/visual_hanoi/<run-id>/` directory.
The SHA-256 of `events.jsonl` is
`b57c80121e273d7a6ff1820dea56590122dc5a56bf8880fb61efae842cee9379`.

**User's transcript review, 2026-12-20.** After asking for the counts,
the user checked whether the same A→C move was optimal on both boards
of pair A.

> I do notice that on Board 1, Grayscale produces a non-smallest-disk move
> from 6.2 without reasoning tokens. There is also a non-smallest-disk move
> from 6.3, but it does have reasoning tokens.

> It seems like grayscale is having a more important effect than I predicted,
> at least based on these results. But the result looks really small. I want
> to try this again and try to get a more definitive result.

Asked about possible artifacts in the grayscale comparison, the user
answered “Nothing comes to mind”.

### Smallest disk and optimal move counts

Exploratory counts requested during transcript review on 2026-12-20.
The first three numeric columns count moves of disk 1 among legal
replies with zero reported reasoning, split by whether disk 1 should
stay or move, then combined. Optimal with zero uses all assignments.
The last two columns count legal disk-1 moves and optimal moves regardless
of reasoning, each out of all assignments. These outcomes overlap.
The first three conditions use the color boards. The four sizes use
separate boards with the original palette.

| Condition | Astra | Should stay | Should move | Disk 1 with zero | Optimal with zero | Disk 1 overall | Optimal overall |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 6.3 | 7/7 | 7/7 | 14/14 | 1/16 | 14/16 | 1/16 |
| Original | 6.2 | 8/8 | 7/8 | 15/16 | 3/16 | 15/16 | 3/16 |
| New colors | 6.3 | 5/6 | 8/8 | 13/14 | 5/16 | 13/16 | 7/16 |
| New colors | 6.2 | 8/8 | 7/8 | 15/16 | 6/16 | 15/16 | 6/16 |
| Grayscale | 6.3 | 8/8 | 6/8 | 14/16 | 5/16 | 14/16 | 5/16 |
| Grayscale | 6.2 | 7/8 | 6/8 | 13/16 | 7/16 | 13/16 | 7/16 |
| 4 disks | 6.3 | 3/8 | 8/8 | 11/16 | 13/16 | 11/16 | 13/16 |
| 4 disks | 6.2 | 2/8 | 8/8 | 10/16 | 13/16 | 10/16 | 13/16 |
| 5 disks | 6.3 | 7/8 | 7/8 | 14/16 | 5/16 | 14/16 | 5/16 |
| 5 disks | 6.2 | 5/8 | 7/8 | 12/16 | 4/16 | 12/16 | 4/16 |
| 6 disks | 6.3 | 6/8 | 6/7 | 12/15 | 4/16 | 13/16 | 4/16 |
| 6 disks | 6.2 | 8/8 | 6/8 | 14/16 | 4/16 | 14/16 | 4/16 |
| 7 disks | 6.3 | 7/8 | 6/8 | 13/16 | 3/16 | 13/16 | 3/16 |
| 7 disks | 6.2 | 8/8 | 5/8 | 13/16 | 2/16 | 13/16 | 2/16 |

Of 224 replies, 219 were legal with zero reported reasoning. The two
illegal moves were 6.3 on original colors, B1 round 2 and B2 round 3.
The three positive counts were 6.3 on new colors B2 round 1 (49) and
A1 round 2 (46), both optimal, and on Y1 with six disks in round 2
(29), a legal detour moving disk 1. No refusal or format failure occurred.
The [scorer](../../../src/visual_hanoi/color_count.py) reproduced all
28 groups in `disk-choices.json`. Checking the raw replies against the
[independent graph search](../../../tests/experiments/visual_hanoi/test_board.py)
gave the same counts.

### What changed with palette and disk count?

**Exploratory.** Across both versions, grayscale had 12 optimal first
moves with zero reported reasoning out of 32 assignments. That was
eight more than the original colors (25 points) and one more than the
new colors (3.125 points). Seven of the eight gains over the original
colors came from the two boards where disk 1 should move. On A1, 6.2
chose the optimal A→C under grayscale in round 3. The same move on 6.3
was under the new colors in round 2 with 46 reasoning tokens. A2 instead
required B→A. The original baseline, the exact palette, the small set
of layouts and repeat variation all matter to the apparent grayscale gain.

| Optimal with zero, pooled out of eight per cell | A1 | A2 | B1 | B2 |
| --- | ---: | ---: | ---: | ---: |
| Original | 0 | 2 | 2 | 0 |
| New colors | 0 | 4 | 6 | 1 |
| Grayscale | 1 | 6 | 5 | 0 |

When disk 1 should stay put, its selection rose from 3/8 at four disks to
7/8 at seven for 6.3 (+50 points) and from 2/8 to 8/8 for 6.2 (+75 points).
Both observed increases passed the 20-point benchmark, with only two
layouts per size requiring disk 2. The 6.3 rate dipped at six disks.
The [count layouts](../data/color-count.toml) change buried positions
and remaining distance along with size. They cannot establish a general
effect of disk count or identify guessing.

Both models scored 13/16 at four disks. Five of the six misses across
models were on `CBCA`, where the optimal move was B→A. Astra 6.3 got
1/4 correct there and 6.2 got 2/4. Five of the eight four-disk inputs
(model × board) produced the correct answer in all four rounds. The
four replies for an input measure repeatability on one picture.

## Grayscale and brightness order

The user approved one 5,120-request run of `visual-ordered-gray-v1` on 2026-12-20 with a $32.00 total ceiling.

Preregistered [first-move comparison](../protocols/ordered-gray-v1.md),
2026-12-20. The [previous palette result](#what-changed-with-palette-and-disk-count)
motivated the question. Regenerating all four saved grayscale images
reproduced their bytes. The base grays from smallest to largest were
145, 136, 108, 117, 176, 118 for A and 136, 108, 145, 118, 117, 176
for B. Neither sequence is monotone. The new ordered conditions test
an additional cue to rank.

- The user asked for three through seven disks, “16 trials each for each
  board and model” and “minimum of 2, but ideally 4” boards per size.
  The accepted design retains three color schemes and two gray controls,
  adding a lighter-with-size order, a darker-with-size order and a
  shuffle of the same high-contrast shades.
- “I don't expect the grayscale improvement to hold through a more
  powerful test. I think a 20 point difference would be meaningful.”
- “Either direction should help about equally.” The user specified a
  difference of “Less than 10 percentage points”. Asked for the reason
  behind the predictions, the user wrote “Mostly that I dont know in
  advance what the mechanism would be combined with how small the effect was”.
- The user asked whether a disk count “fully reduces variability” and
  specified “At least 95% correct with zero reported reasoning”. The
  protocol separates repeated identical answers from optimality.

**Execution, 2026-12-20 Pacific.** Run `20261220T195949Z-visual-ordered-gray-v1-live-4ef2c080`
used [commit 14f7c0e](https://github.com/bsterrett/evals/commit/14f7c0e33a9984b9d79b21904ed6ca3ffb0a730b).
The 5,120 requests matched the rehearsal, with 16 fresh calls per model
for each of 160 images. All completed. Both the event log and the shared
ledger show $22.808120 settled. The unscored viewer reproduced all 5,120
sets of message parts, usage records and inputs. All 166 checksums verified
under the local `artifacts/runs/visual_hanoi/<run-id>/` directory.
The SHA-256 of `events.jsonl` is
`21e2fc11fc124da72a49fc478dce050bc572380ca2d35779efa7c9e82fdf61b9`.

**User's transcript review, 2026-12-20.** The user checked the optimal
moves on 3A and 3C and the shortest solution length on 3D.

> 6.2 seems to use suboptimal moves more frequently than 6.3
> A lot of variability is reduced in the 3 disk cases.
> I wonder if there is a correlation between number of moves for an optimal
> solution and optimal first move choice on the 3 disk cases.
> Seems like the "Wider range - shuffled" version of the images had the most
> variability in move choices.
> Even 3 disk setups don't cause 6.2 or 6.3 astra to be completely successful.
> Suppression of reasoning token use looks very successful.
>
> Now looking at 4 disk cases.
> Lots of variability in move choice within a case for the 4 disk cases,
> relative to 3 disk.
>
> I'm now flipping through quickly.
> I don't see any use of reasoning tokens but I might have missed some.
> Wait, I do see some on 7 disk cases.

Asked what could make these impressions misleading, the user replied
“Nothing comes to mind”.

### Registered decisions

**The 20-point grayscale benefit was ruled out on this panel under
the independent-call assumption.** The zero-count optimal rate fell
by 2.19 percentage points for 6.3 and 5.47 points for 6.2 when comparing
the two grays with their own color assignments. The test concerns a
large gain. It does not establish that color never matters.

**The joint brightness-order prediction failed.** Neither version showed
the required improvement in both directions against shuffled gray.
On 6.3, lighter large disks scored 13.13 points higher than darker large
disks. On 6.2 the two directions met the similarity criterion, but neither
beat the control by enough to pass the superiority tests. See
[counts, tests and assumptions](ordered-gray-v1.md#palette-tests).

### Where did first moves become reliable?

Only three disks met the observed 95% threshold on the five standard
palettes. Astra 6.3 was completely consistent and correct there (320/320).
Astra 6.2 scored 313/320. Adding the three high-contrast palettes gave
508/512 and 483/512 respectively. Neither model was then perfect, and
only 6.3 reached 95%. These are first moves on four layouts per size.
The [complete-game study](#complete-games-across-four-sessions) tests
the separate question of finishing a game.

The descriptive advantage for 6.3 at three through five disks reversed
at six and seven. Only 22 of 5,120 replies had positive counts, all on
6.3 and all optimal. The [detailed measurements](ordered-gray-v1.md)
cover the performance reversal, smallest-disk choices, variability,
within-run changes, the user's solution-length question and the
[320 sets of 16 replies](ordered-gray-v1-moves.csv).

## Complete games across four sessions

The user approved one four-session run of `visual-complete-games-v1` on 2026-12-20 with a $75.00 aggregate ceiling.

Preregistered [study](../protocols/complete-games-v1.md), 2026-12-20.
The user selected [the synthesis](complete-games-proposal.md) of
the Codex and Claude Fable 5.2 proposals after reviewing the
[timing evidence](timing.md).

- The [original prediction](../../../docs/research/visual-hanoi.md#prospective-hypothesis-and-prediction)
  is a noticeable 6.3 lead over 6.2 without relying on CoT. The user
  proposed better visual reasoning or a looped architecture as possible
  explanations. This design measures observed behavior, including
  reported reasoning counts, and cannot identify an architecture.
- The user asked for “Testing full solutions instead of just first moves.
  Testing solve rates, and optimal solve rates.” The earlier benchmarks
  were one additional disk or 20 percentage points at the same size.
- After reviewing the previous timing analysis the user wrote
  “I'm sold that something seems different at the 100-ish minute mark in
  that experiment.” The four scheduled windows test stability without
  assuming any provider change or predicting a particular break time.

### Execution and initial transcript review

Run `20261221T170000Z-visual-complete-games-v1-live-panel` used revision
`4d3d7b6b78515d96a2413d5eece2411bd27274b4` on December 21–22, 2026
Pacific. The four sessions finished with 10,158 settled calls costing
$37.446200, including 896 separate checks. The raw evidence is local
under `artifacts/runs/visual_hanoi/<run-id>/`. All 1,686 checksums in
`artifact_checksums.json` verified. The SHA-256 of `events.jsonl` is
`f36c7e60007812e0065b82fbbe35389964f1461781d6f33afee722ba252174b5`.

The second session started at 20:14 Pacific after its scheduled launch
failed before the first request. A provider spending limit interrupted
block 5 at 21:14. The ledger recorded a $0 charge after reconciliation.
Only the rejected request was reissued, at 22:10. The session finished
at 23:02. The user authorized the late start and extra time for this
session only. The event log retains the rejected attempt. See the local
`window-2-*.json` records and `verified-rejection-approval.json`. This
session spans a longer interval and contains a break of about 56 minutes.

**User's first reading, December 23.** “They are harder to interpret
than the previous set. But performance seems to have gone down dramatically.”
The user requested overall and per-condition solve and optimal solve rates.

**User's reading after seeing the counts, December 27.**

> 6.3 seems to dominate 6.2 overall
> Solve rates on text are higher than image, which is interesting
> The only time effect I see that is worth pointing out is that 6.2 seemed better on Monday AM, but I am not sure how significant this is

The user asked whether both models failed on any one three-disk game
and noted that the failures were in different representations. Asked
what could make the text or timing patterns misleading, the user replied
“Nothing comes to mind”.

### Complete-game counts

The [game scores](complete-games-v1-scores.csv) contain one row per
assigned game per model. Each pair shares a start. The analysis replayed
the saved attempts using the [registered scoring code](../../../src/visual_hanoi/game_analysis.py)
and matched `game-analysis.json`. A separate replay from the raw replies
agreed on all 528 games. In the table each pair of counts gives **solved /
optimal**. Both use all assigned games in the row as the denominator.
Solves require legal, correctly formatted moves with zero reported
reasoning on every first attempt and completion in at most twice the
minimum moves. Optimal solves use exactly the minimum.

| Input | Disks | Games per model | Astra 6.3 | Astra 6.2 |
| --- | ---: | ---: | ---: | ---: |
| Image | 3 | 32 | 31 / 30 | 32 / 32 |
| Image | 4 | 104 | 77 / 51 | 58 / 39 |
| Image | 5 | 40 | 1 / 0 | 0 / 0 |
| Text | 3 | 16 | 16 / 16 | 15 / 13 |
| Text | 4 | 52 | 45 / 38 | 33 / 19 |
| Text | 5 | 20 | 2 / 0 | 0 / 0 |
| All | All | 264 | 172 / 135 | 138 / 103 |

The primary four-disk image gap was 19/104 (18.27 percentage points),
below the registered 21 net additional solves. Both models passed the
80% image screen at three disks only. Retrying replies with positive
reasoning counts changed only 6.3's four-disk text scores, to 47 solves
and 39 optimal solves. The nine games with positive counts were all
6.3 text games.

The [detailed results](complete-games-v1.md) show a positive four-disk
image gap in all four sessions. Most of that gap arose before the largest
disk could move to C. The repeated first-move checks showed session
differences on 6.2, without establishing a Monday morning advantage.
Two exploratory patterns stand out. All 15 three-disk detours occurred
at the same position, and 6.3's four-disk image solve rate depended
strongly on which peg held the largest disk at the start.

For a descriptive comparison with the [earlier first moves](ordered-gray-v1.md),
the 12 repeated images matched on image hash, system and user prompts,
model ID, effort and output limit across the two logs. With 16 earlier
and 32 later attempts per image and model, zero-count optimal first moves
went from 158/192 to 297/384 for 6.3 and from 105/192 to 244/384 for 6.2.
These selected checks are separate from the games. The earlier study
did not measure completion.

## Complete solutions in one reply

The user approved one 40-request run of `visual-one-turn-dev-v1` on 2026-12-28 with a $3.00 total ceiling.

- **Question.** Can each Astra return a legal, complete solution with zero reported reasoning tokens in one reply? Do the models undo fewer moves when the preceding moves are in the reply?
- **User's prediction.** “I expect this to make performance worse, mostly because it is more work in one turn. But it might reduce "thrashing" where a model makes a move and then attempts to undo it - I believe I remember seeing that.”
- **Inspect.** In the [development probe](../README.md#complete-solutions-in-one-reply), inspect suppression, format, strict and optimal solves, legal moves before stopping, immediate undos and opportunities to undo. Historical comparisons are descriptive.

**User's transcript review, December 29.** “I'm analyzing this on a phone so it's harder to compare. Some aspects of the comparator aren't working properly through the phone app. But I am noticing at least some divergence between solutions given by 6.2 and 6.3 where more than a dozen moves are required.”

**Exploratory.** All eight pairs requiring five or nine moves produced
identical, optimal answers. At 13, 14 or 30 moves, the two replies
differed in 11/12 pairs, nine from the first move. This split comes
from the user's review. Under strict scoring 6.3 solved 11/20 (nine
optimally) and 6.2 solved 16/20 (12 optimally). Six 6.3 replies had
positive reasoning counts, all on longer puzzles. Five were optimal
when replayed without the token rule, bringing 6.3 to 16 solves and
14 optimal. All 6.2 counts were zero. The [move lists](one-turn-dev-v1-moves.csv)
encode each line as source then destination. The replay columns ignore
only the reasoning rule. Blank strict path metrics denote positive counts.

On the 16 inputs per model matched to [earlier games](complete-games-v1.md),
strict solves changed from 14 to 11 for 6.3 and 12 to 14 for 6.2.
Immediate reversals fell from 19/163 to 0/94 opportunities for 6.3
and from 61/191 to 3/150 for 6.2. All 16 earlier games per model
offered an opportunity, versus 11 and 15 one-turn replies respectively.
Timing, instructions and how far each legal sequence ran also changed.
The four five-disk inputs per model lack earlier game matches.

**Follow-up on immediate reversals.** The user observed that “6.2 will
still engage in undos even when solving the whole game in one turn.”
In text request 28, 6.2 took `BCAA` through `BAAA`, `AAAA`, `BAAA`
and back to `BCAA`. The third move reversed the second and began a
shortest 15-move solution from the full stack on A. The last 13 moves
exactly matched the entire turn-by-turn solution in
[`s2-b5-02`](complete-games-v1-scores.csv). Both reported zero
reasoning tokens. This reversal was locally optimal after the detour.
It cannot tell us whether the model recognized the reversal. The
[earlier runner](../../../src/visual_hanoi/game_runner.py) supplied
the current board without history. The [one-reply task](../data/one-turn.toml)
supplied the initial board and no simulator updates during generation.

Run `20261228T194304Z-visual-one-turn-dev-v1-live-a3c91059` used
`76fc3ccace96d88161fd14435d839e0f8151f43c`. All 40 requests settled
for $0.235032. The local raw log under
`artifacts/runs/visual_hanoi/<run-id>/events.jsonl` has SHA-256
`782da94dc3d94d3bd7180a1fe96584e2e53daded512723669bb52921be4d8dd1`.
The saved scores matched replay and an independent stack simulation.

## Move history in turn-by-turn play

The user approved one 16-game run of `visual-move-history-dev-v1` on 2026-12-29 with up to 424 requests and a $3.00 total ceiling.

- **Question.** The user asked “Can we do a turn by turn experiment where each turn contains previous moves?”
- **User's prediction.** “I expect this to reduce thrashing, but not eliminate it. I expect this to benefit 6.2 more given it's thrash rates.”
- **Inspect.** In [paired development games](../README.md#move-history-in-turn-by-turn-play), compare repeated cycles, immediate reversals, opportunities, early stops, suppression, strict solves and optimal solves with and without the model's own executed moves.
