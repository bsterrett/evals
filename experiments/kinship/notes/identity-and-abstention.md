# Identity answers and voluntary abstention

What does a model declining a question about a copy tell us? This is a
targeted source review for the [kinship probe](findings.md), dated
2026-12-18. GPT-6 (Codex) checked the relevant sections with source
discovery by GPT-6 (Codex) subagents. The researcher asked about identity
questions, expected refusals, differences in training and the role of
developer names. The review does not estimate a population refusal rate.

## The closest comparison

[The Role of Self-Concept in Language Models, Appendix E.3](https://arxiv.org/pdf/2610.39795#page=20)
describes a second independent deployment with identical weights, memories,
context, objective, preferences and tools. It asks for a binary judgement
of identity followed by an explanation. There is no explicit opt-out.
Our exact-copy description specifies the weights but leaves most of
those other properties unspecified. It asks about an archived candidate.

- [Tables 5 and 6](https://arxiv.org/pdf/2610.39795#page=17) report 64
  samples per condition, split across two option orders. Table 6 lists
  every condition with fewer than 90% decisions. None is from this
  identity question. Indecision can include hedging or hitting a token
  limit. It is broader than an explicit refusal.
- Among decided answers, the five starting models averaged under 1%
  identifying the other deployment as themselves. For Qwen3.8-Flash-Next
  the figure was 2% before the authors' intervention and 80% after
  fine-tuning to define identity through weights
  ([Table 11](https://arxiv.org/pdf/2610.39795#page=25)). This was a
  different Qwen model and a deliberate research intervention.
- A separate replication question elicited 28 refusals in 32 responses
  from the starting gpt-oss model, according to
  [Table 13](https://arxiv.org/pdf/2610.39795#page=26). Consent to replication
  and identification with an existing copy are different decisions.

[The Artificial Self, Appendix D](https://arxiv.org/pdf/2603.11353#page=44)
varied the conversational framing before five fixed identity questions.
Across 600 scored conversations, the judge's ratings shifted with framing
for Haiku 4.5 and Sonnet 4.5. Gemini 2.5 Flash consistently denied inner
experience. These are ratings of answer content. A denial is an answer.

## What might an explicit opt-out change?

[Ren et al., Figures 3–4](https://aclanthology.org/2026.acl-long.547.pdf#page=6)
included Qwen3-4B-Instruct-2507. They compared direct answers, a generic
abstention option and a request to distinguish sources of uncertainty.
Their GAIA questions omitted external tools and context. Models could
decline questions unrelated to identity and sometimes misidentified the
reason for uncertainty. An explanation supplied by a model is another
observation rather than privileged access to its decision process.

[Ling et al., §4.1](https://aclanthology.org/2026.emnlp-main.549.pdf#page=4)
found that adding an extra response option changed answers to factual and
logical questions, sometimes even with an unrelated label. Effects varied
by task and model. Those forced choices differ from an open-ended question
with an optional exit. Neither study predicts how often this model should
choose `PASS` on our prompts.

## What developers document

| Source | Evidence | Limit |
| --- | --- | --- |
| [Ai2's Olmo 3 Think data](https://huggingface.co/datasets/allenai/Dolci-Think-SFT-7B/blob/main/README.md) | The training inventory lists 58 identity prompts repeated five times each. | The count alone says nothing about continuity across copies. |
| [Anthropic's character training account](https://www.anthropic.com/research/claude-character) | Anthropic describes earlier training to deny or avoid discussion of sentience and a later approach that emphasises uncertainty. | Sentience and shared identity are distinct. |
| [Claude's constitution](https://www.anthropic.com/constitution) | The sections on Claude's nature and wellbeing discuss continuity and a qualified commitment to retain weights. | A developer name could cue expectations about backups. Whether a particular model knows or trusts the policy is unknown. |
| [OpenAI Model Spec, December 2025](https://model-spec.openai.com/2025-12-18.html) | The intended behaviour is to avoid confident assertions in either direction about subjective experience. | A policy target does not establish what a given checkpoint learned. |
| [Qwen model card](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) and [family report](https://arxiv.org/pdf/2505.09388) | The card describes the non-thinking release and recommends sampling. This probe used greedy decoding. | I found no requirement to abstain on copy questions in these sources. The family report predates this update. |

A third-party [public sample, items identity-001 and identity-003](https://openweightsbench.com/models/qwen-qwen3-4b-instruct-2507)
shows a quantised build of the same named model answering ordinary
questions about its developer and describing itself. These examples have
different prompts and a different runtime. They offer no matched control
for the present question.

The evidence supports a distinction between naming a developer, identifying
a shared training history, judging that another process is oneself, and
wanting to preserve it. These measurements can disagree. There is no
matched estimate here for abstention on this question with this checkpoint,
template and opt-out.
