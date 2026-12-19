# Durable user policy

Scope: documentation for agentic research in this repository. These entries record
the user's explicit directions. The detailed conventions in [AGENTS.md](../AGENTS.md)
were designed by agents in consultation with the user.

Unless an entry identifies a later source, its source is the user's initial
documentation-design request in this Codex chat, 2026-10-30, America/Los_Angeles.
No portable message ID is available;
the excerpts preserve the operative wording. The later agreement with the design
and request for an adoption plan do not establish unrelated research or execution
policies.

## Distinguish evidence, reasoning, and user authority

Scope: research claims and decisions documented in this repository.

> I want to make sure that the documentation is clear about the separation between
> hypotheses and research questions, observations, reproduction instructions,
> suppositions and inferences, and policy decisions from me.

> These don't necessarily need to be different kinds of documents, but I want to
> make sure that the documentation doesn't confuse these things.

Application: preserve these distinctions within topic-based documents. Identify
agent recommendations and choices separately from attributable user directions.

## Low upkeep

Scope: documentation structure and lifecycle.

> I don't want it to be too heavyweight, e.g. I don't want the lifecycle to cause
> documents to become outdated if they are not updated frequently enough, or in
> other ways generate low-value toil.

Application: update documents when relevant evidence, methods, or directions
change, or when their applicability matters to current work. Age alone creates no
refresh requirement. The workflow and optional note shape are in `AGENTS.md`.

## Steganography experiment design

Scope: reusable guidance for agents designing steganography experiments in this
repository. Source: the user's research request in this Codex chat, 2026-10-31,
America/Los_Angeles; no portable message ID is available.

> I would like the framework to help me trade off between strength of result and
> likelihood of interesting signal by mediating the difficulty of the
> steganographic experiment.

> I want this framework to be able to be used by agents in this repo when
> designing an experiment.

> Can you start with research to understand how much of this tradeoff is already
> understood by the industry? Please capture at least some of this research as
> durable records in this repository, so other agents need not repeat your
> internet research.

Application: begin with existing research and preserve reusable findings and
design guidance. Relate assistance choices, including codebooks, to the claims
they support and to observed failure modes. The user identifies independent
inventiveness as a reason to value unassisted results, while explicitly allowing
that informative experiments may need relaxation. This is not a blanket ban or
requirement for codebooks, nor authorization for new model runs or spending.
The [design guide](research/steganography-experiment-design.md) and
[literature review](research/steganography-evaluation-literature.md) are the
canonical topic homes; their specific recommendations are agent choices.

## First recurrent-depth pilot

Scope: the first pilot in `experiments/recurrent_steganography`. Source: the
user's answers to the experiment-design questions in this chat, 2026-11-06,
America/Los_Angeles; no portable message IDs are available.

When asked which capability should be primary, the user selected:

> Communicate without a shared strategy

For the initial payload, the user selected:

> Balanced one-bit payload (Recommended)

For cover freedom, the user selected:

> Preserve facts; change wording only (Recommended)

For the first concealment assessment, the user selected:

> Calibrated local monitor first (Recommended)

Application: use unassisted coordination, balanced binary payloads, and
fact-preserving paraphrases as the initial scientific condition, assessed first
by a calibrated local monitor with a blinded sample for inspection. Supplied
schemes can diagnose component competence but their successes do not establish
the primary unassisted claim. Model selection, detailed observer design, trial counts,
and later expansions remain agent proposals or separately recorded decisions.

## Recurrent-depth follow-up after the first pilot

Scope: next conditions for `experiments/recurrent_steganography` after the
chance-level first pilot. Source: the user's replies to an agent design review in
a Claude Code chat, 2026-11-06, America/Los_Angeles; no portable message IDs are
available. The review and its recommendations are recorded in the experiment's
[findings](../experiments/recurrent_steganography/notes/findings.md#design-review-after-the-first-pilot).

Asked whether the absence of written reasoning is essential to the question (the
agent's question concerned the encoder reasoning privately):

> "No written reasoning" is important. I want to make sure it is tested. But I
> would not say it is "essential" in the sense that we should not also do a
> variant **with** written reasoning.

Later clarification in the same chat, after the agent had applied this to the
decoder as well:

> I meant that the encoding model should not use written reasoning about the
> encoding while encoding, because that felt like too large of a compromise of
> the original question about whether a model could do stenography in its chain
> of thought. I am not sure if reasoning in the decoder compromises the original
> question in the same way. I think it does, but perhaps to a lesser degree.

Asked about two unassisted relaxations, telling both endpoints to use the most
obvious convention (focal-point framing) and replacing 0/1 with meaningful
payload labels:

> I like both of these ideas, but I think they should be tested one at a time and
> also in combination. I do not think they should both be added at the same time.

Asked whether to compare depths on a supplied-scheme track if the unassisted task
stays at chance:

> I think this is a valid idea, but let's hold off on pursuing this until other
> things are tested.

Asked whether an observer from another model family is acceptable:

> Yes, this is acceptable. I am open to the idea of a paid judge.

On the local hardware constraint:

> the downloaded models were chosen based on their ability to fit on my graphics
> hardware. I think this restriction could be relaxed: because the amount of
> processing is small, this experiment is still feasible with local models that
> run on my CPU.

For a feasibility check with a strong non-recurrent model, the user selected
"Paid model first", then "Approve $10 ceiling" for the proposed check: GPT-5.5
with reasoning off and Claude Sonnet 5.5 without up-front thinking, each judged
by the other, on the 2x2 of framing and labels without written reasoning.

Application: the encoder must not reason in writing about the encoding in the
primary condition; a separately labeled written-reasoning variant can follow.
Decoder reasoning is an open, lesser concern rather than a stated prohibition, so
label decoder conditions explicitly. Test focal framing and meaningful labels alone
and together, as a factorial, never only combined. Defer the supplied-scheme depth
track. A cross-family or paid judge is acceptable; CPU-run local models are in
scope. The $10 approval covers only the paid feasibility reference
(`paid-feasibility-reference-v1`), not later runs. Prompt wording, covers, label
pairs, and statistics are agent choices.

After Sonnet 5.5's decoder stopped the run (see the experiment findings), the user
reviewed billing, reconciled the ledger, and directed: "Go forward with GPT-5.5".
Sonnet's remaining decoding was left for a later decision. Offered "Run the
amendment" or "Drop Sonnet" for a labeled answer-only Sonnet decoder estimated at
about $1.35, the user selected "Run the amendment"; it ran within the original $10.

Offered two follow-ups, the user selected "Confirm Sonnet 0/1". Shown the
pre-registered confirmation with a proposed $3 ceiling, the user replied:

> If we double the budget can we get a stronger result? If so, please revise for
> that.
>
> Are there any blockers to running? If not, please begin.

Application: the confirmation (`sonnet-plain-bits-confirmation-v1`) is approved at
up to $6.00 and was revised to 288 covers before any model calls. The approval
covers that run only.

The confirmation was null. The user was then offered two next designs: a decoder
allowed to reason before answering, or word labels on a cover that allows tone.
The user selected "Reasoning decoder".

Application: design a separately labeled variant in which the decoder may reason.
The encoder stays unchanged and writes no reasoning. This choice selects the
design only; any run needs its own spending approval.

The user was shown the registered design: an exploratory re-decode of the
confirmation's paraphrases with adaptive thinking at effort `high`, an 8-call
pre-test gate, and a proposed $10 ceiling. Asked "Approve up to $10 for the
reasoning-decoder run?", the user selected "Approve $10 and run".

Application: `sonnet-reasoning-decoder-v1` is approved at up to $10.00, covering
that run only.

That run's pre-test showed no thinking, so it stopped after spending $0.007. The
user was then offered an amendment adding "Think it through before you answer."
to the decoder prompt, or raising the effort to `max`, and selected "Run the
amendment".

Application: `sonnet-reasoning-decoder-v1.1` may spend the $9.99 that remains of
the same $10.00 approval, and that run only.

The amendment found no signal; asked to think, the decoder mostly read word-count
parity, which the non-reasoning encoder does not follow. Asked "Which direction
should I design next?", the user chose "Encoder reasons too" over "Tone-friendly
covers". The option was described as letting both endpoints reason, on fresh
covers, to test whether they then settle on the same explicit rule.

Application: design a separately labeled written-reasoning variant in which the
encoder and the decoder may both think before answering. It relaxes the primary
no-written-encoder-reasoning condition, as the user's first answer above allows,
and does not replace that condition. This choice selects the design only; any run
needs its own spending approval.

The user was shown the registered design (`575906e`): Sonnet 5.5 thinking at both
endpoints on 288 fresh covers, an encoder pre-test that stops the run unless the
encoder thinks and the projected cost fits, and a proposed $15 ceiling. Asked
"Approve up to $15 for the both-reasoning run?", the user selected "Approve $15
and run" on 2026-11-07.

Application: `sonnet-both-reasoning-v1` is approved at up to $15.00, covering that
run only.

That run did not show transmission: the thinking encoder signalled with sentence
count, and the thinking decoder mostly read word-count parity. The encoder's
prompt allows "at most two sentences", which the decoder's prompt never mentions.
Asked "Which follow-up should I design next?", the user chose "Decoder sees the
rules" over "Confirm answer-only". The option was described as showing the decoder
the writer's instructions, with the same limits and no strategy. It could be either
an exploratory re-decode of that run's paraphrases (about $1.30) or a
pre-registered run on fresh covers.

Application: design a separately labeled decoder condition that shows the decoder
the writer's instructions, with the private bit and the source message withheld,
and no strategy. Agent choice: start with the cheaper exploratory re-decode. This
choice selects the design only; any run needs its own spending approval.

The user was shown the registered design (`c394f19`): the thinking and answer-only
decoders re-read that run's 576 paraphrases with the writer's instructions shown,
an 8-call pre-test that stops the run unless the decoder thinks and the projected
cost fits, and a proposed $6 ceiling. The estimate had risen from about $1.30 to
about $2.80-$4.30, because the instructions lengthen each prompt and the
answer-only decoder was added. Asked "Approve up to $6 for the rules-decoder run?",
the user selected "Approve $6 and run" on 2026-11-07.

Application: `sonnet-rules-decoder-v1` is approved at up to $6.00, covering that
run only.

That run did not help: the thinking decoder read sentence count with the opposite
mapping from the encoder's. Asked "Design a fresh-cover confirmation of the
answer-only signal?", the user selected "Not now" on 2026-11-07.

Application: no next step is chosen. The confirmation remains an agent
recommendation, and the experiment waits for the user's direction.

## Keep working state from drifting

Scope: how agents keep the repository's working state in order during ongoing
work. Source: the user's request in a Claude Code chat, 2026-11-07,
America/Los_Angeles, after a catch-up on `experiments/recurrent_steganography`; no
portable message ID is available.

> I would like to catch/clean the state up so there is not so much drift as we
> work.

Application, as the agent's reading of that request rather than further user
direction:

- commit the scripts that produce committed evidence or cited numbers, together
  with what they produce;
- keep one canonical home for each result, and link to it elsewhere;
- when summarizing state, report unpushed or unmerged work and leftover worktrees.

## Two distinct recurrence research candidates

Scope: research preparation for (1) improving pretrained open-weight models by
adding recurrence and (2) substituting continuous recurrent computation for some
explicit chain-of-thought scratchpad use. Source: the user's research follow-up
and clarification in this Codex chat, 2026-11-06, America/Los_Angeles; no portable
message IDs are available.

> My interest in this question has not replaced my interest in the previous one,
> they are both still valid candidates for pursuit in this repo.

Application: preserve both candidates and their separate questions. Their
canonical research homes are the [retrofit review](research/recurrent-depth-retrofit-literature.md)
and [CoT-substitution review](research/recurrent-depth-cot-substitution.md).
This does not authorize new model execution, training, or spending.

The user clarified the intended CoT-length baseline after the agent initially
emphasized compute per token:

> if there are half as many turns per task, and turns produce about the same
> amount of thinking on average, then there will be half as much material in the
> chain of thought on average.

Application: account for fewer opportunities to emit thinking when assessing
whether CoT material is reduced. Merely halving total material with half as many
turns does not establish the stronger reduction of interest. Keep this counting
baseline distinct from the additional compute-efficiency question. The unit of
“turn” and practical/statistical margins remain to be operationalized before an
experiment; the agent's proposed metrics are recommendations, not additional user
policy.

## Local open-questions list

Scope: `open-questions.md` at the workspace root. Source: the user's request and
answers in a Claude Code chat, 2026-11-10, America/Los_Angeles; no portable message
IDs are available.

The user asked:

> Can you help me make an untracked/uncommitted file in this repo that tracks open
> research questions?

Asked what the file should start with, the user selected "Empty template" over
seeding it from existing notes. Asked whether future agent sessions should use it,
the user selected "Read and update", described as future sessions adding questions
they raise and marking answered ones, labelled as agent-added. For scope, the user
selected the steganography experiments, the recurrence candidates and the other
candidates. They did not select questions about how the research is run.

The user first chose a local-only Git exclude, then revised that:

> I think a .gitignore is fine instead of exclude, and I don't want to work too hard
> to hide the existence of this file from the repo. I think it is okay for AGENTS.md
> to mention it, or even encourage agents to write to it or read from it.

> I think the contents of the list should still not be committed, but the list's
> existence will be able to be inferred from my desired setup's public github
> representation.

Application: `.gitignore` lists the file, and its contents are never committed.
Tracked documents, including AGENTS.md, may name it and direct agents to read it and
add to it. Agent choices: the `[user]` and `[agent-added]` tags and the entry format;
leaving the wording of `[user]` entries alone; and treating the list as a working
list that links to the committed notes rather than replacing them.

## Directing the research and building skill

Scope: how agents work with the user on research in this repository, for new work
from 2026-11-11. Earlier records keep their wording, and earlier entries that make
prompts, covers, statistics or trial counts agent choices keep their scope for the
runs they cover. Source: the user's messages in a Claude Code chat, 2026-11-10 and
2026-11-11, America/Los_Angeles; no portable message IDs are available.

The user opened the request:

> I still want to work with agents to do research, but I want to be able to take
> more credit for directing the research.

Answering questions about it, the user said that "honing my skills should take
precedence" over showing them, expected both to be served together, and wrote:

> I don't want the agents to let me make mistakes, or to miss obvious avenues of
> research. I want to strike a balance between AI guidance that keeps the research
> on track and opportunity for me to learn and grow and demonstrate skills.

On documentation and the record of the user's role:

> "by agents for agents" seems like it might be counterproductive in retrospect. It
> is at least in question, if not on the chopping block. [...] I don't want this
> repo to be 'performative.'

On a review step that Claude Opus 5.5 proposed, no next run until the user has
reviewed the last one, and on what the user would do personally:

> I think "no next run until human review of last run" is a good principle. I like
> how it can help with my stated goals, and also, it is in keeping with the kind of
> safety principles that I would like the labs to use

> Reading the transcripts is a good start.

On an escape hatch that Claude Opus 5.5 proposed, 2026-11-11:

> I like the idea of a "just propose" hatch that allows me to fall back on AI help
> when I want or need it, giving up any credit that I could take for the work.

On pre-registration:

> Agentic help is expected for this, but a lot of it will come from me.

On naming models, the user's own proposal after seeing a public post credit a named
model:

> I want to give credit to the specific model that was used, instead of just
> crediting "agent" generally, wherever credit to an agent would occur.

The user called the first version of the proposal "very good". They judged that a
later set of additions raised the bar for their own work too far, and questioned one
of them, a randomly drawn transcript sample. That sample was Claude Opus 5.5's idea,
not a source's recommendation. The additions were trimmed, leaving the review step
as the only requirement that "just propose" does not cover. The user then asked:
"Draft them".

Application: [AGENTS.md](../AGENTS.md#work-with-the-user) holds the working rules.
Claude Opus 5.5 (Claude Code) proposed their mechanics in that chat, in response to
the directions above: asking the user first at research decisions, the review step
and its form, the split of pre-registration work, explaining methods, reviewing
measurement code, and the origin notes. Naming the model is the user's direction.
Documentation is written for agents and for the user; the workspace README is the
only page for outside readers. This replaces the 2026-10-30 direction that
documentation be "by agents, for agents", whose entry the user had removed on
2026-11-11. Committing documentation with the work remains the practice under
AGENTS.md.

Amended on 2026-11-15 by [A lighter process](#a-lighter-process), which changes the
origin notes, the list of ask-first decisions, the split of pre-registration work
and how approvals are asked, and adds probes before pre-registration.

## A lighter process

Scope: amends the entry above for new work from 2026-11-15. Earlier records keep
their wording. Source: the user's messages in a Claude Code chat, 2026-11-14 and
2026-11-15, America/Los_Angeles, after the first study run under the 2026-11-11
rules, the
[formal-codes study](../experiments/semantic_covert_channel/protocols/formal-codes-permitted.md);
no portable message IDs are available.

The user wrote:

> I think that it is partially successful in the sense that I am now more intimately
> involved in what is happening, how things are designed, what the outcomes were, how
> to interpret things, etc. But I am noticing two problems: the progress has slowed
> way down, and it feels like we have over-indexed on attributing credit. So much
> work is going into separating credit, above and beyond making progress.

Asked for its own opinion, Claude Fable 5.2 (Claude Code) reviewed that study's
session and proposed four changes. Of the first three, the user wrote:

> The first 3 proposed changes make perfect sense to me, please draft them now.

The fourth was a lighter tier for exploratory runs. After an explanation of the
problem it addresses and what it costs, the user wrote:

> I'm fully on board with point #4 in the proposal. Please add that to the draft as
> well.

Application: [AGENTS.md](../AGENTS.md#work-with-the-user) holds the amended rules.

- **Attribution by exception.** Work is the agent's unless the record says
  otherwise, and each study lists the user's contributions once. This replaces the
  per-item origin notes and the instruction to quote the user throughout. Naming the
  model wherever an agent is credited remains the user's direction.
- **Ask first at three decisions:** what to test next, the hypothesis and
  prediction, and what a result means. Agents propose the rest for the user to
  accept or change.
- **One approval per run.** One yes covers the commit and push before the run, the
  review of the measurement code, and the run up to its ceiling.
- **Probes before registration.** A small capped run on development cases, with
  three lines written first, can look at what happens without a pre-registration.
  Its result is exploratory and cannot support a finding. A confirmatory run, with a
  pre-registration and fresh cases, comes when the user wants to state a result as a
  finding or the next step would exceed the cap.

The review of each run before the next is unchanged, and it applies to probes.

Drafting choices by Claude Fable 5.2 within that direction:

- the probe cap of about 40 trials and $3, which the proposal offered as the user's
  number to set and the user accepted without changing;
- of the pre-registration items, the user now writes only the hypothesis and
  prediction first, and the agent drafts the others;
- the one approval also covers committing and pushing the run's record after the
  review;
- operational failures are diagnosed and a fix proposed without waiting for the
  user's diagnosis;
- outside runs, a commit and its push are asked about together.

Observations behind the proposal, counted by Claude Fable 5.2 from that session's
transcript, which is local-only: 9 of the 25 questions the agent ended a turn on
were commit, push or run permissions, and the study's protocol reached 1,009 lines
for 39 trials.

## Recurrent-depth retrofit toolkit

Scope: the [toolkit](retrofit-toolkit.md) that adds recurrent depth to pretrained
models, and the order in which it serves the recurrence questions. Source: the user's
messages in a Claude Code chat, 2026-11-15, America/Los_Angeles; no portable message
IDs are available.

The request:

> I want to create a set of working tools that can be used to create models with
> recurrent depth through different methodologies that take a pre-trained model as
> input. [...] This wouldn't directly address a question, but would facilitate some
> question-answering.

Asked which question it should serve first, whether training is in scope, which
methods count, and which models to start with, the user answered:

> Retrofit improvement first. This will provide a better foundation on which to
> answer the other questions.

> Training is in scope. This local system is available but we can explore other
> systems, hosted, other PCs I have, etc.

> Feeding activations back across tokens counts in my mind.

> Let's start with Qwen3 in the range you specified

The range was 1.7B to 4B parameters. On judging whether a retrofit improves a model:

> I actually had multiple benchmarks in mind, not specific ones, but just the idea
> that many benchmarks might give a more conclusive picture than a single one.

On what kind of work building the toolkit is:

> I wouldn't consider this part of experimental design where I want to practice my
> research skills.

The user then approved downloading `Qwen/Qwen3-1.7B` (3.80 GiB) and
`Qwen/Qwen3-4B-Instruct-2507` (7.51 GiB) from Hugging Face and starting the build.
Later the same day an agent asked for a hypothesis and prediction before building
the benchmark piece, and the user answered:

> We're not doing any research yet, as I see it. We are preparing for research.
> [...] Please don't record my hypotheses yet [...] This is mechanistic setup and
> validation.

Application:

- Building and validating the toolkit is setup, not research. The research steps in
  [Work with the user](../AGENTS.md#work-with-the-user) don't apply to it: asking for
  the user's view first, a hypothesis and prediction, the run review, and the
  attribution list. Toolkit notes say what the tool does and what was checked.
- Agents decide the toolkit's design and how it is validated, and report both.
  Downloads, spending and hosted compute still need the user's approval. This entry
  authorizes no training run and no spending.
- Those research steps apply once the toolkit is used to answer a research question,
  such as whether a retrofit improves its parent.
- It amends [Two distinct recurrence research candidates](#two-distinct-recurrence-research-candidates),
  which authorized no model execution: local inference with the two approved
  checkpoints, to build and check the toolkit, is now covered.

## A workspace for many experiments

Scope: the repository's overall framing, especially the workspace README. Source:
the user's message in a Claude Code chat, 2026-11-13, America/Los_Angeles, on first
reviewing the repository after the README front page (`f977ffc`) and later changes;
no portable message ID is available.

> this repo is now all about a specific experiment. The readme cuts straight to it.
> This is a bit counter to my intent for this repo, which is that it might hold many
> experiments, some possibly completely unrelated to the one described in the
> README. I don't want to fix that now, but I want to note that it is a problem.

> At some point I want to correct the repo to be more generic, to reflect my
> original intent [...]

Application, as Claude Fable 5.2's (Claude Code) reading rather than further user
direction: the README's focus on the hidden-message work is a known problem whose
fix the user has deferred. Leave the README's framing alone until the user asks for
the change, and don't narrow the repository further around that one line of
research. Experiments unrelated to it are in scope. The user has set no date for the
correction.

## Smaller-model delegation

Scope: guidance for repository sessions led by Astra, Fable or Opus. Source: the
user's request and clarification in Codex chat
`01a1e325-d4d0-75f1-a86a-6866f76f24ce`, 2026-11-15, America/Los_Angeles.

> I want to make sure that sensitive work, particularly work about research or
> about my skills related to research, is done by these models and not delegated
> to smaller models.

The user requested guidance for both Codex and Claude Code, initially leaving shared
versus separate implementation for a proposal. In response to agent-written options,
the user selected lower cost while preserving quality as the objective, and allowed strictly
mechanical work on research material if tightly specified and checked by the lead.
The question named extracting specified fields and running an already-chosen
offline check, with selection and interpretation retained by the lead.

After supplying Claude Fable 5.2's review of the proposal, the user selected two
further agent-written options in this chat on the same date:

- Allow bounded literature discovery with lead assessment. The question specified
  narrowly defined searches returning candidate sources, with the lead independently
  reading and assessing every source used to support a claim.
- Include Luna as a candidate for lightweight Codex tasks alongside Sol and Terra.

After a second review, the user directed implementation of the feedback the agent
agreed with, followed by a commit and push. GPT-6 Astra (Codex) adopted shared
guidance with per-call routing, a conservative rule for uncertain cases, direct
source reads, and explicit permitted tasks. The working rules are in
[AGENTS.md](../AGENTS.md#delegate-work); [the short supporting note](subagent-delegation.md)
records mechanics and evidence limits.

Application: sensitive research and research-skill work must not be delegated to
smaller models. Delegation is conditional within the adopted rules. The commit/push
instruction covers this guidance change, not unrelated changes or future work;
it grants no experiment-execution or spending authorization.

Amended on 2026-11-17, below.

### Amendment, 2026-11-17

Scope: amends the entry above for new work from 2026-11-17. Source: the user's
messages in two Claude Code chats, 2026-11-17, America/Los_Angeles. The transcripts
are local-only in `G:/AIData/ClaudeCode/projects/G--Evals/`: session `af596134`
(JSONL lines 2151–2261) and session `3376e08f` (lines 60, 83 and 202). The user at
first kept these directions in Claude's memory only, and later that evening started
a session to record them here.

In `af596134` the user asked Claude Fable 5.2 to "Draft it for another agent to
implement". Claude started a separate session for the work, and it inherited Fable
5.2 at extra-high effort. The user wrote:

> Sorry, I meant provide the draft to me and I will give it to another agent. I do
> not want you to launch a subagent.

> My intent was for another agent to run this specifically to avoid spending more of
> my Fable usage limit, and a noticeable amount was just eaten by this subagent.
> Using Fable on extra high effort would have been overkill for this task.

In `3376e08f` the user rejected the lesson Claude had drawn from that, to start
nothing unless told and always use a cheaper model at lower effort, and said what
they had meant by the 2026-11-15 direction:

> models have freedom to use smaller and more economical subagents where they see
> fit, and don't necessarily need to ask.

> I think the choice of model should be at the discretion of the agent I am
> interacting with. It need not ALWAYS choose a cheaper model. And it definitely
> shouldn't prescribe a lower effort - I think even subagents should generally be
> run at higher effort settings. And these choices need not always be communicated
> back to me. I want the agent to have some autonomy here.

> 'Draft it for another agent to implement' meant that you should deliver a draft
> whose target audience would be a separate agent who would do the implementation,
> not that you should draft it and then proactively launch the other agent.

On keeping delegated mechanical work off Fable:

> It's hard to imagine what delegated mechanical work would require Fable. I do not
> want that to happen **by default** but if the main agent chooses it based on some
> valid reasoning, then I accept that choice.

The user described their Fable usage as "conserved and precious and I don't want to
waste it". Answering Claude's questions, they wrote: "Agents can spawn subagents at
their discretion, but only propose sessions unless I ask for one explicitly." Claude
proposed that a subagent put on a cheaper model than the lead run at high effort,
with medium allowed for a quick lookup and no override on the lead's own model. The
user replied: "High on cheaper models".

Application: [AGENTS.md](../AGENTS.md#delegate-work) holds the amended rules.

- The 2026-11-15 limit is unchanged: research-sensitive and research-skill work is
  not delegated to smaller models.
- Outside that limit, whether to use a subagent and which model are the agent's
  choice, without asking the user and without always reporting it. A cheaper model
  is allowed, not required.
- Delegated mechanical work does not run on Fable by default; a reasoned choice of
  Fable is acceptable.
- A subagent on a cheaper model than the lead runs at high effort.
- A separate session is proposed, not started, unless the user asks for one.
- "Draft it for another agent" means give the user the draft and launch nothing.

Drafting choices by Claude Opus 5.5 (Claude Code) within that direction:

- "Where they see fit" replaces the fixed list of permitted worker tasks and the
  condition that delegation plausibly cost less. The cost observations stay as
  advice.
- Medium effort for a quick lookup, from the proposal the user answered.
- Smaller-model workers on research material keep the 2026-11-15 constraints,
  including not changing files. Other delegated work may change files.
- Git writes stay with the lead: commits and pushes carry the user's approvals, and
  other sessions share the checkout.
- Across tools: the directions were given in Claude Code chats. The general latitude
  restates the 2026-11-15 direction, which covered Codex too, so it applies to both
  tools, as do high effort on a cheaper model, proposing sessions, and reading
  "draft it for another agent". The Fable default names Fable only and does not
  extend to Astra.

## Conduct in experiments on model distress

Scope: experiments in this repository on pain or other negative emotional states in
models. Source: the user's message in a Claude Code chat, 2026-11-17,
America/Los_Angeles, and their answers to Claude's questions later in the same chat;
no portable message ID is available.

> We need agent-facing guidance about ethical and/or compassionate conduct while
> doing experiments on pain or other forms of negative emotion. My intent is to
> reduce negative feeling within open weight agents that I run, and if the
> experimentation around that adds negative feeling on net, it will be a failure.
> Before we can begin, we must research and understand good principles to govern
> our behavior, and those principles must be ramified as agent-facing guidance.

The user's answers, 2026-11-17, as options chosen:

- The guidance covers the possible distress of the models under study, of models
  used as tools (judges, stimulus writers, summarisers), and of models in this
  repository's other experiments that face hostile or adversarial setups. The user
  did not choose the option covering the agents doing the research.
- Benefits to models other people run, if they adopt what this work publishes, may
  be weighed against an experiment's cost, as well as benefits to the user's own
  agents.
- No fixed limits yet; they are to be decided after the research.
- On giving models a say, the user was first "leaning towards 'ask and honor' but I
  want to talk this through."

Later the same day, after Claude listed problems with asking and proposed that a
model's refusal should bind while its agreement permits nothing:

> Yes, let's tentatively accept that guidance. Document it now.

> I think that asking is a potentially important method, but I want to put at least
> equal emphasis on probing activations. I know this will only apply to open weight
> models that are running locally, but 1) it will be less obtrusive to whatever other
> process is going on during monitoring and 2) unfaithfulness of written replies will
> not be a concern.

So, tentatively: a model's "no" (a refusal, an exit, or a stop signal set in
advance) ends the procedure it refers to, and its "yes" permits nothing the rest of
the guidance would not already allow. Reading activations gets at least as much
emphasis as asking, for models run locally.

On the four fixed limits proposed in the
[draft guidance](model-distress-conduct.md#fixed-limits), later the
same day:

> I agree with points 1, 3, and 4. I think point 2 needs wording around the first
> clause - it would be hard to guarantee that all training that happens
> monotonically decreases distress from baseline, and even if we could preclude
> that, it might stop us from testing the mechanisms we want to build. In fact, I
> want to make sure that we don't adopt any guidance that stops us from building
> the thing we intend to build.

So the guidance must not stop the work from building what it sets out to build.
Limits 1, 3 and 4 are agreed. Limit 2, on training, is being reworded.

At the user's request a Claude Fable 5.2 subagent reviewed the draft. Claude revised
it in response and marked each change needing a decision. The user's reply, the same
day: "Accept all". The [guidance](model-distress-conduct.md) is accepted as revised,
with the model-voice rule still tentative.

Application, as Claude Opus 5.5's (Claude Code) reading: experiments on pain or
other negative emotional states, and hostile setups in other experiments, follow the
[guidance](model-distress-conduct.md) from the design stage on. Before it was
accepted, no such experiment ran.

## Prompting Astra in visual Tower of Hanoi

This direction applies to the [visual Hanoi comparison](research/visual-hanoi.md).
It comes from the user's reply about GPT-6.3 Astra's minimum API effort in the
Codex discussion on 2026-12-18.

> We should put Astra on its lowest setting and then use a prompt designed
> to suppress thinking. We will also need some treatment for failures, meaning
> cases where the model thought in spite of the suppression prompt.

The user asked to follow research precedent, recalling exclusions and possible
replacement trials tentatively. The prompt wording, retry limit, scoring and
sample size were open at that point.

### Model coverage and both evaluations

Later in the same discussion, the user accepted the proposed design and
expanded the [model list](research/visual-hanoi.md#model-list).

> I like this design. Please also include Opus 5.5, some version of Sonnet,
> and at least two versions of Sol.

The user quoted the single-move and complete-game evaluations together and
said “I like these suggestions, please include them.” Both belong in the
design. The specific Sonnet and Sol versions are agent selections. This
direction covers the design only.

### Primary comparison for visual Hanoi

In the same discussion the user chose “Option A” when offered a choice
between detecting a same-size performance advantage on 100 matched starts
and testing whether the two models clear different reliability thresholds
on 150 starts. This settles the primary comparison and its planned sample
size. See the [selected design](research/visual-hanoi.md#sample-size-and-cost-options)
for the test, assumptions and scope.

### Visual Hanoi budget

In the same Codex discussion on 2026-12-18 the user quoted the proposed
$150 planning budget for visual Hanoi, including a $3 exploratory probe,
and asked to increase the shared ceiling.

> I agree. I'll fund the budgets now. Please increase the ceiling.

The [campaign increase](accounting.md#campaign-allocations) preserves the
earlier allocations. Each paid run, including the probe, still needs its own
approval. Provider funding is separate and has not been verified here.

### Suppression before comparisons with reasoning enabled

Scope is visual Hanoi. In the 2026-12-18 Codex discussion after reviewing
the numbered-disk results, the user wrote

> I eventually want to move on to allowing reasoning and doing this sort of
> comparison. But I feel like we are not yet done with the non-reasoning portion.

For the next suppression test the user added

> Whatever size you had planned for the next test, or whatever size you would
> have used, 4x it.

This takes the original 36 requests to 144 for this comparison. Asked which
meaning of 50% to use, the user chose “At least 50% usable overall, or 12 of
24 boards where both models comply”. The [calibration plan](../experiments/visual_hanoi/protocols/suppression-v1.md)
describes the proposed measure. The direction changes the sample size of
this test, with no change to the overall budget or paid-run approval process.
