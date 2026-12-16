# Architecture Decision Record (ADR) Template

Save new ADR files to `.harness/docs/adr/NNNN-decision-title.md` and record their summary in §4 of [`STATUS.md`](../../STATUS.md).

```markdown
# ADR-{{NNNN}}: {{SHORT_TITLE_OF_DECISION}}

- **Status:** {{Proposed | Accepted | Deprecated | Superseded by ADR-XXXX}}
- **Date:** {{YYYY-MM-DD}}
- **Deciders:** {{Author / Engineering Team}}
- **Technical Area:** {{Architecture | Database | Security | API | UI | Infrastructure}}
- **Linked Tickets:** `{{TICKET_ID}}`

---

## 1. Context and Problem Statement

{{Explain the technical background, domain constraints, or engineering challenges motivating this decision.}}

## 2. Decision Drivers

- {{Driver 1: correctness / precision / security}}
- {{Driver 2: operational reliability / maintainability}}
- {{Driver 3: performance / developer ergonomics}}

## 3. Considered Options

### Option 1: {{OPTION_1_NAME}}
- **Pros:** {{Advantages}}
- **Cons:** {{Drawbacks / Risks}}

### Option 2: {{OPTION_2_NAME}} (Chosen)
- **Pros:** {{Advantages}}
- **Cons:** {{Trade-offs}}

## 4. Decision Outcome & Rationale

**Chosen Option:** **Option 2: {{OPTION_2_NAME}}**

{{Explain why this option was chosen and how it protects system correctness and simplicity.}}

## 5. Implementation & Verification Implications

- **Code Impact:** {{Modules/services enforcing this rule}}
- **Verification Approach:** {{Unit/integration tests or automated checks validating compliance}}
- **Living Status Registry:** Record in `STATUS.md` §4 under `DEC-{{NNN}}`.
```
