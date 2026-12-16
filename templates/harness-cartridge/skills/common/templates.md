# Development Document Templates

| # | Template Name | Primary Persona | Intended Usage |
| :--- | :--- | :--- | :--- |
| **T1** | Execution Blueprint (5 Output Scaffolding) | `architect` | Mandatory Plan-First Gate format before writing application code |
| **T2** | Feature Ticket Specification | `architect` / `verifier` | Feature tracking file at `.harness/tickets/<TICKET_ID>.md` |
| **T3** | Pull Request Description | `verifier` | Technical description for feature or bug-fix PRs |
| **T4** | Git Handoff Block | `verifier` | Copy-ready explicit git commands for execution by the User |
| **T5** | Module Roadmap / TODO (`TODO-<TRACK>.md`) | `architect` | Living Step/Sub-step tracker with Post-Completion Audit & HITL Testing gates |

## T1. Execution Blueprint Template (5 Output Scaffolding)

```markdown
# Execution Blueprint — {{TICKET_ID}}: {{FEATURE_TITLE}}

## 1. System Impact Summary
- **Affected Modules:** `{{MODULES}}`
- **New / Modified Files:**
  - `{{path/to/file}}` — {{Change description}}

## 2. Database & Schema Updates
- **Models & Migrations:** {{Schema changes, constraints, indexes, or "None"}}

## 3. API, Queue & UI Contract
- **Interfaces / DTOs:** {{Input/output contracts}}
- **UI / Worker Behavior:** {{User-facing or background behavior}}

## 4. Unit & Integration Test Strategy
- **Automated Tests:** {{Happy path, boundary, auth/security, and error cases}}
- **CLI Checks:** `{{VERIFY_CMD}}`

## 5. Architecture & Risk Notes
- {{Trade-offs, blast radius, and rollback/mitigation notes}}
```

## T2. Feature Ticket Template (`.harness/tickets/<TICKET_ID>.md`)

```markdown
---
ticket_id: {{TICKET_ID}}
module: {{MODULE_NAME}}
phase: Architecture
status: In Progress
branch: feat/{{TICKET_ID}}
last_updated: {{YYYY-MM-DD}}
---

# {{TICKET_ID}} — {{FEATURE_TITLE}}

## 1. Objective & Acceptance Criteria
{{Concise problem statement and verifiable acceptance criteria}}

## 2. Deliverables
| ID | Component | Target Path | Status | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `D1` | {{Component}} | `{{path}}` | Pending | {{Notes}} |
```

## T3. Pull Request Description Template

```markdown
## Summary
Implements **{{FEATURE_TITLE}}**.

### Changes
- **Data / Schema:** {{Summary or N/A}}
- **Core / API:** {{Summary}}
- **UI / Client:** {{Summary or N/A}}

### Verification
- [x] `{{VERIFY_CMD}}` passed
```

## T4. Git Handoff Block Template

```bash
git status
git add {{explicit_file_paths}}
git commit -m "{{type}}({{scope}}): {{imperative_summary}}"
git push -u origin {{branch_name}}
```

## T5. Module Roadmap / TODO Template (`.harness/docs/TODO-<TRACK>.md`)

```markdown
# TODO-{{TRACK_NAME}} — {{MODULE_TITLE}} Roadmap

- **Track / Module:** `{{TRACK_NAME}}`
- **Status:** In Progress
- **SSOT Sync Targets:** `.harness/STATUS.md`, `.harness/PROJECT_CONTEXT.md`, `{{EXTRA_SSOT_FILES}}`

## Step 1: {{STEP_1_TITLE}} *(Window 1)*
- [ ] `1.1` {{Sub-step deliverable & target path}}
- [ ] `1.2` {{Sub-step deliverable & target path}}
- **Verification Gate:** `{{VERIFY_CMD}}`

## Step 2: {{STEP_2_TITLE}} *(Window 2)*
- [ ] `2.1` {{Sub-step deliverable & target path}}
- [ ] `2.2` {{Sub-step deliverable & target path}}
- **Verification Gate:** `{{VERIFY_CMD}}`

---

## Post-Completion Quality Gates (Offered After Final Step)
- [ ] **Additional Stage 1 — Sliced Full-Module Audit:** Partition module into `A1..AK` read-only audit slices covering 100% of scope, resolve any `BLOCKER`/`MAJOR` findings.
- [ ] **Additional Stage 2 — Guided HITL Real-World Testing:** Step-by-step interactive user testing (`TC-01..TC-M`) on the live environment until all scenarios `PASS`.
```
