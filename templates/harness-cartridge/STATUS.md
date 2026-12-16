---
active_role: DEV
active_ticket: {{PROJECT_SLUG}}-INIT-01
current_persona: Architect / Planner (architect)
checkpoint_anchor: CHK-INIT-01
memory_tier: L1-Working / L2-Markdown / L3-Deep Persistent Store
last_updated: {{TODAY_DATE}}
---

# STATUS.md — {{PROJECT_NAME}} Living Status & Relay Board (SSOT)

> **L2 State Cache (Rolling Window K=3):** Keep under `guard.mjs` budget (`<= 14 KB`, `<= 110 lines`). Archive completed checkpoints to [`_archive/CHECKPOINTS_ARCHIVE.md`](_archive/CHECKPOINTS_ARCHIVE.md).

## 1. Active Session & Repository Snapshot

| Field | Current Value | Notes |
| :--- | :--- | :--- |
| **Role / Ticket** | `DEV` · `{{PROJECT_SLUG}}-INIT-01` | Initial harness cartridge scaffolded |
| **Active Track** | Initial Architecture & Setup | Update with current roadmap track |
| **Git Branch** | `{{BASE_BRANCH}}` | Repo: `{{PRIMARY_REPO}}` |
| **Local Runtime** | `{{VERIFY_CMD}}` | Update with local server / DB details |
| **Harness Setup** | Pure AGY Cartridge (`harness-engine` + `.harness/`) | `guard.mjs` PreToolUse hooks + Auto-Refine Gate |

## 2. Active Tasks & Checkpoint Relay (Rolling Window K=3)

| Checkpoint ID | Track & Phase | Status | Summary |
| :--- | :--- | :--- | :--- |
| `CHK-INIT-01` | Harness Bootstrap (`DEV:architect`) | 🟢 Completed | Scaffolded `.harness/` cartridge and `.agents/` workspace marker. Ready for initial requirements & architecture planning. |

## 3. Module Readiness

| Module | Path | Deliverables | Status |
| :--- | :--- | :--- | :--- |
| Core | `src/` | Initial setup | 🟡 Planned |

## 4. Locked Architectural Decisions (`DEC-xxx`)

| ID | Summary | Reference |
| :--- | :--- | :--- |
| `DEC-001` | Project uses single-owner governance (`harness-engine` + `.harness/`) and `senior-dev-minimalism` | `.harness/AGENTS.md` |
