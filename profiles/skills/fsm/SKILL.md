---
name: fsm
description: Design or review a state machine with deterministic decisions and explicit outcomes.
disable-model-invocation: true
---

Model behavior as explicit state transitions: `decide(state, event) → (next_state, actions)`.

Keep decisions deterministic. Supply time, randomness and external observations as inputs.
Execute actions separately and feed outcomes back as events.

Distinguish intent, execution and observed outcome. Represent uncertainty explicitly.
Reconcile ambiguous outcomes before retrying non-idempotent actions.

Make invalid transitions difficult to represent. Test transitions, invariants and failure sequences.
Use the simplest representation that makes the behavior clear.

Optional references: `~/.claude/skills/fsm/references/` covers technique, actors, TypeScript, hot paths and sources.
