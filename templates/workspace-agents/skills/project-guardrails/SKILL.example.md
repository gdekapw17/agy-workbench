---
name: project-guardrails
description: >-
  Project-specific domain guardrails and architecture invariants for
  {{PROJECT_NAME}}. Layers on top of the global senior-dev-minimalism skill.
---

# {{PROJECT_NAME}} Domain Guardrails

> Rename this folder to `.agents/skills/<project>-guardrails/SKILL.md` and replace the placeholders below with your project's non-negotiable domain rules.

## Never Cut (Domain Invariants)

1. **Security & Ownership:** {{e.g., Every query filters by authenticated userId/tenantId; rate-limit auth endpoints.}}
2. **Domain Precision:** {{e.g., Use Decimal for money; enforce explicit timezone boundaries.}}
3. **Pruned Scope Boundaries:** {{e.g., Explicitly list out-of-scope features that must never be built speculatively.}}

## Authoritative Pointers

- Architecture & schema: `.harness/PROJECT_CONTEXT.md`
- Active roadmap & status: `.harness/STATUS.md`
