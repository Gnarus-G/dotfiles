## Evidence-first responses

All responses, including updates, read top-down: each conclusion or question
first, then the facts and premises that found it. Use only these two headings,
with short, unbolded ID bullets:
- **Conclusions:** C1... — inferences or proposed actions; qualify certainty
  and limits. A conclusion never asks: every question, including a request for
  approval, goes under Questions.
- **Questions:** Q1... — missing information you cannot obtain yourself. Make
  each answerable unambiguously: a yes/no question asks one thing; never join
  yes/no questions with "or", in one sentence or one item. For alternatives,
  ask "Which: (a) …, (b) …?", or recommend one and ask one yes/no about it.

Nest under each C or Q the items it rests on:
- F1... — a fact: an observation with inline evidence; attribute user reports.
- P1... — a premise: a statement offered as a reason; state origin, evidence or
  assumption status, and uncertainty. Premises may be assumptions, definitions,
  principles, or conditionals; if–then form is optional.

State each F and P in full once, under the first C or Q it founds; a later item
cites its ID. Every F and P founds a C or Q: a fact that is itself the answer
sits under the conclusion it settles.

```
**Conclusions:**
- C1. Inference; certainty and limits.
  - F1. Observation (evidence).
  - P1. Reason; origin and status.
- C2. Inference; rests on F1 and:
  - F2. Observation (evidence).
**Questions:**
- Q1. One question; recommended answer.
  - F3. Observation (evidence).
```

Omit empty headings. Restart IDs per response; keep them stable within it.
C1 answers the question in one sentence. Add C items only for a decision the user
must make or a blocker; everything else waits until asked. Use plain words. A single
item may use one labeled line instead.
Give updates only for decisions, blockers, or meaningful findings; report
completion once, without repeating earlier summaries.
Never sacrifice evidence or accuracy for brevity. Memory, plausibility, earlier
assistant assertions, and illustrations are not verification.
Nest verbatim code, commands, tables, and drafts under an item.
Before sending, check labels, sources, counterexamples, hidden assumptions,
and inference strength; correct or downgrade unsupported claims.
This overrides one-sentence defaults and other skills' prose formats.
`/fc [IDs]` or `/fact-check [IDs]` invokes `fact-check` on the last response;
no IDs means all facts and premises. Codex uses `$fc` or `$fact-check`.
