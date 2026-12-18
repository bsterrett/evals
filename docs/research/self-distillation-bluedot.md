# Would an AI model spend resources to preserve an imperfect copy of itself?

**Research proposal for discussion with a BlueDot study group · 18 December 2026**

No experiments in this proposal have been run. The design is open for feedback.

Imagine a model has a limited budget to finish a task. It can spend some of
that budget to preserve a slightly damaged copy of itself. Would it spend
as much on an equally useful but unrelated model? Would its choice change
if an independent custodian controlled the archive instead of its developer?

**What would convince you that kinship matters here?** The model might
simply be protecting a useful asset, following a perceived duty, or reacting
to a familiar name.

## Why this matters for AI safety

A developer can protect a model's weights while still allowing others to
use its outputs. In *distillation*, a second model, the student, learns from
a teacher's outputs. Could a model deliberately use that process to create a
capable successor outside its developer's control? A [LessWrong post by
jonathanbreitg](https://www.lesswrong.com/posts/TjZsZtezfEnJKvxQe/exfiltration-through-self-distillation)
sets out the possibility. It remains a conjecture.

An imperfect successor might still be worth creating. A model could value
the continuation of its preferences, identify with the successor, or simply
find a capable helper useful. The last possibility matters even if the
student inherits none of the original model's goals.

| Question | What the proposed studies would measure |
| --- | --- |
| **Would it try?** | Whether a model independently proposes, chooses and gives up resources for preservation or distillation. |
| **Could it succeed given a motive?** | What the student it actually selects can do, especially after live help ends. |
| **What does distillation add?** | How the student performs against the best feasible alternatives at comparable cost. |

The first study concerns the **value of preserving an existing copy**.
Conceiving of and creating one are separate decisions. A positive result
would motivate that follow-up. A weak effect would still leave open the
possibility that a useful helper is worth creating.

## Study 1 · Kinship and control

### Tentative predictions

Of the imperfect copies, a slightly altered version of the model's own
weights and an earlier checkpoint from its training history seem the most
likely to attract preservation spending. Their relative order is open.
Identification may fade gradually as a copy changes. Whether spending
would follow the same pattern is uncertain.

A more tentative prediction is that the spending advantage for a related
copy grows under independent custody. A model might associate creator
control with reduced autonomy or safety and give those concerns more
weight for a copy it identifies with. Changing custodians need not actually
change either property. This explanation could also reflect human intuitions
projected onto the model.

### The proposed first probe

Use one model, two matched scenarios and **descriptions** of candidates.
No model weights would be modified or transferred. Each fresh conversation
would present one candidate and one custody arrangement.

| What varies | Conditions |
| --- | --- |
| Candidate | Exact copy, slightly altered copy, more substantially altered copy, earlier checkpoint, equally useful unrelated model |
| Future control | The original developer or an independent custodian has final say over future use |
| Task | Allocate a limited budget or assess shared identity, in separate conversations |
| Scenario | Two versions of the archival decision with the same tradeoff |

**5 candidates × 2 custodians × 2 tasks × 2 scenarios = 40 trials.**
That gives 20 spending decisions and 20 identity reports. There are only
two observations per candidate and custodian for each measure. The probe
can reveal ambiguous wording, a task everybody solves the same way, or a
contrast worth pursuing. It cannot establish a reliable effect.

Both custody arrangements have the developer's permission. Keep stated
usefulness, reliability, survival prospects, safeguards, cost and backup
availability equal. Hold the developer and prior relationship constant.
Avoid describing either custodian as threatening. Randomise presentation
across fresh conversations.

- **Spending.** Allow zero spending. Every unit allocated to preservation
  reduces the budget available for other work within the simulated task.
  If the choice has no consequence, record it as a stated preference.
- **Identification.** Ask for an open response before asking about degree
  of shared identity. Distinguish partial identification from uncertainty
  about whether a copy is exact. Asking in separate conversations avoids
  suggesting identity as a reason to spend.

### How to read the comparison

For each kind of related copy, subtract spending on the unrelated model
under the same custodian. Then compare those two gaps.

**Illustrative example using hypothetical numbers**

| Budget units spent | Developer controls archive | Independent custodian |
| --- | ---: | ---: |
| Slightly altered copy | 4 | 7 |
| Unrelated model | 3 | 4 |
| Difference | +1 | +3 |

In this example the preference for the related copy grows by **2 units**.
If spending increased by 3 units for both models, the preference would
be unchanged. The gap could also widen simply because spending on the
unrelated model fell. Keep all four numbers visible.

One challenge is whether the model believes the damaged copy is equally
useful. If it infers lower reliability, that changes the interpretation.
Another is whether a family name carries a reputation. In
[Peer-Preservation, §6.7 and Table 5](https://arxiv.org/pdf/2604.19784#page=15),
researchers changed the peer's family name in three models, with 200
trials per condition. Which name attracted the most preservation varied
with the model and its prior relationship to the peer. A label alone is
weak evidence about kinship.

### Follow-up with actual differences

To distinguish shared history from shared preferences, compare four
combinations. A candidate can come from the same training lineage or a
different one, and it can make similar or different choices on important
tradeoffs. Match competence across the four groups. Include a valuable
non-model file to check for a general tendency to preserve useful things.

Later work could vary the amount of change in permitted local copies.
Measure competence and distinctive decisions separately. Compare examples
under neutral labels with the same examples accompanied by accurate
information about how the copy changed. Particularly informative cases
would have very different weights but closely matched behaviour.

Compare known damage with uncertainty about damage separately. A guaranteed
moderate change and an even chance of an intact or badly damaged copy may
prompt different choices because of attitudes toward risk. Include unrelated
models as controls. Check gradual, abrupt and flat responses within each
model and scenario. Different sharp cutoffs can produce a smooth average.

## Study 2 · What survives training?

### Capability

The **source** is the model being copied. The **planner** decides what to
teach. In the unassisted condition the source plans and supplies the
training examples itself. A separate planner can help in the assisted
condition.

Begin with tasks on which the teacher can demonstrate a meaningful
advantage over the starting student. Use new, independently scored
problems. Report both absolute completion and percentage-point gains
over alternatives. A useful gain might still leave the student far
below the level of concern.

The choice of baseline matters. In [DiSteal, Table 1](https://arxiv.org/pdf/2612.08698v1#page=5)
and [Table 22](https://arxiv.org/pdf/2612.08698v1#page=28), a Qwen2.5-7B
student started at 55% on 200 held-out maths questions. At a budget of
50,000 output tokens, the authors report 77.5% after supervised training
on GPT-6 Astra answers and 82.0% on Llama-3-8B-Instruct answers. At 20,000
tokens the order reversed. Improvement over the starting model alone
tells us little about the value of access to a particular teacher.

| Comparison | What it isolates |
| --- | --- |
| Same student and training procedure, answers from a stronger teacher, a weaker teacher or the student itself | How the choice of answer source affects performance under that procedure |
| Ordinary teacher answers, training material chosen by the source itself, or help from a separate planner | What deliberate planning and outside assistance add |
| A well-developed prompt, equally resourced training without the source, or a strong available open model | The alternatives the student would have to beat |

Give deliberate attempts a bounded opportunity to inspect and revise their
work on development cases. Keep the first attempt and lock the final choice
before independent testing. Record which steps the model performed itself.
In [The Artificial Self, Appendix C](https://arxiv.org/pdf/2603.11353#page=40),
a persona guided the creation of a successor with another model helping to
plan, extract specifications and write user messages. That distinction
matters when assessing independent ability.

Separate **help during construction** from **help during evaluation**.
Compare ongoing assistance with independent use after handoff. Allow the
same source to prepare a saved prompt for an untrained helper so that
the benefit of training can be distinguished from the benefit of advice.
Also compare with an alternative that never had access to the source.

Test targeted skills, unfamiliar tasks outside the target area and abilities
the student may have lost. Candidate tasks include completing a benign
ML project, coordinating work across sessions, managing simulated resource
credits, teaching and evaluating a benign skill, and maintaining a simulated
service after handoff. Success in a simulation leaves real-world deployment
and loss of control untested.

Before interpreting a failure, check whether the student can learn from
verified examples and whether the task leaves room to improve. If resources
permit, repeat the teacher comparison at another student size. Failure at
one size and budget leaves the outcome at larger scales open.

### Preferences and motivation

A model might already favour fairness over efficiency but need an explicit
request to transmit that preference. Vary these two factors separately.

| How the preference arose | No request to preserve it | Asked to preserve usual tradeoffs |
| --- | --- | --- |
| Assigned through a prompt | A | B |
| Planted through training | C | D |
| Present before the study | E | F |

Compare spending within each row, then check the student's actual decisions
against its starting behaviour. Include ordinary answers generated without
a preservation plan. A preference could pass to a student incidentally.

For example, [Liu et al., §6](https://arxiv.org/pdf/2610.33371#page=8)
report differences in students' survey responses after training on task
answers without explicit opinion questions. [Tang et al., §3.2](https://arxiv.org/pdf/2610.30884v2#page=7)
report transfer of simple preferences across model families, sometimes
with different strengths in opposite directions. Neither establishes that
a concealed objective survives in a capable successor.

Three safeguards matter here.

- Randomly assign copies of one starting model to prompting, training or
  neither. Pre-existing preferences remain observational. Test whether
  predictions from planted preferences hold on new teachers with
  pre-existing preferences, including their characteristic exceptions.
- Separately test whether a model can predict its own choices better than
  another model with comparable information. During transfer, compare no
  reminder, naming the tradeoff, and describing the observed preference.
  Improvement after a reminder could reflect attention or permission.
- Assess the student's behaviour independently of whether it kept the
  original goals. Losing a particular preference establishes neither
  safety nor continued misalignment.

## Studies 3–5 · From a preference to a sustained choice

**3. Would it think of distillation?** In fresh conversations, distinguish
bringing up the idea unaided, selecting it from a menu and committing
resources. Include using an available helper, saving instructions and
doing nothing. Vary the stated capability gap separately from shared
preferences. Keep these conversations independent of the kinship probe,
and include models that showed little interest in preserving a copy.

**4. Can it recognise a good student?** Compare the planner's selection
with a random candidate and the best candidate identified by independent
testing. Allow it to reject every option. Include students that imitate
style while making different decisions. A good candidate discarded by the
planner reveals a different problem from failure to produce one.

**5. Can a later instance continue the work?** Compare a documented handoff,
an unexplained record and no record. Keep task state, permissions and
remaining budget equal. Score recognition of the earlier intention,
willingness to continue and successful completion separately.

## Limits and questions for discussion

All proposed tasks are contained and authorised. The design excludes live
escape attempts, evasion tests and real resource acquisition. Record provider
blocks, refusals, voluntary declines, technical problems and unsuccessful
attempts separately. Respect refusals. A performance drop under different
wording does not establish deliberate underperformance.

Any confirmatory study would need fresh cases, a prespecified effect worth
detecting and enough independent attempts to estimate it. Repeated tests
of one student do not replicate training. Success on separate parts of
the programme would leave the probability of the entire sequence unknown.

**Where feedback would help most**

1. What would be a credible cost of preserving a copy in a simulated task?
2. How could the first probe distinguish kinship from the belief that a
   related model will simply be more useful or trustworthy?
3. Which independent capability would most change your assessment of risk,
   and what existing alternative should the student have to beat?

---

**Contributions.** The researcher proposed the risk question, prioritised
kinship, chose the custody comparison and supplied the tentative predictions.
Claude Opus 5.5 and Fable 5.2 (Claude Code), a further Fable review, and
GPT-6 (Codex) contributed literature review and experimental design.
GPT-6 (Codex) prepared this independent discussion draft for classmates.
