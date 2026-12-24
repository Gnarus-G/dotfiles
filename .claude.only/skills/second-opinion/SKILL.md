---
name: second-opinion
description: Ask Codex to independently assess a question, diagnosis or proposed solution.
disable-model-invocation: true
---

Give Codex (`codex exec --profile review`) the original question, relevant facts and constraints.
Withhold your conclusion and preferred solution. Ask for an independent assessment without editing files.
Compare both answers against the evidence. Report material disagreements and unresolved uncertainty.
If Codex cannot complete the assessment, say so.
