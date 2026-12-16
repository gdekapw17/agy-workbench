# AGENTS.md — {{PROJECT_NAME}} Development Controller (SSOT)

> **Project Cartridge** for `{{PRIMARY_REPO}}`, aligned with **Antigravity (`harness-engine`)**. Governs `DEV`, ad-hoc `REVIEWER`/`QA` via [`.harness/configs/workspace-config.json`](configs/workspace-config.json), **Single-Model Single-Window Execution**, Auto-Refine Gate, and on-demand skills.

---

## 1. Persona Access Matrix (Enforced by `guard.mjs`)

| Resource / Path | `architect` | `coder` (`DEV`) | `verifier` (`DEV`) | `reviewer` | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `src/**`, `app/**`, `apps/**`, `packages/**`, `routes/**`, `resources/**`, `database/**`, `lib/**`, `.agents/**` | RO | RW | RO | RO | Application source & workspace skills |
| `tests/**`, `test/**`, `spec/**` | RO | RW | RW | RO | Automated unit & integration tests |
| `.harness/tickets/**`, `.harness/docs/**`, `.harness/PROJECT_CONTEXT.md` | RW | RO | RW (`tickets/**`) | RO | Tickets, ADRs, roadmaps & architecture |
| `.harness/reports/**`, `.harness/evidence/**`, `.harness/STATUS.md`, `.harness/_archive/**` | RW | RW | RW | RW | Reports, evidence, checkpoints |
| `.harness/AGENTS.md`, `.harness/configs/**`, `.harness/skills/**`, `.harness/tools/**` | Locked | Locked | Locked | Locked | Requires explicit approval + `harness_unlocked: true` + `(coder)`, then immediate re-lock |

---

## 2. Single-Window Personas & 2-Tier Adaptive Routing

- **Personas:** `architect` -> `coder` -> `verifier`, plus ad-hoc `reviewer`.
- **Tier 1 (Fast-Track Bypass):** Minor UI/CSS tweaks, 1–2 file fixes (`<50` lines), copy edits not altering DB schemas, financial/security logic, or public contracts, OR explicit `"langsung"` prompts. Skip Auto-Refine Gate pause and 5 Output Scaffolding. Execute & verify in `coder`, then reset `current_persona` directly to `Architect / Planner (architect)`.
- **Tier 2 (Full Lifecycle + Auto-Refine Gate):** New features, DB schema changes, auth/security/core business logic, or `>2` modules. Inspect `STATUS.md` (lines 1–35) + real code/schema, output **Refined Task Brief + Execution Blueprint (5 Output Scaffolding) + Window Sizing**, and wait for `ok` / `lanjut` before coding. Transition `architect` -> `coder` -> `verifier` -> `architect`.
- **Ad-Hoc PR Review (`reviewer`):** Skip Auto-Refine Gate & 5 Output Scaffolding; audit read-only and write findings under `.harness/reports/<PR-SLUG>/` with `(reviewer)`.
- **Authorization Lock:** Never change `active_role` (`DEV` <-> `QA`) or `qa_phase` (`1` -> `2`) without explicit user authorization.

### 2.1 Single-Model Persona Synchronization

1. Run all phases sequentially on the active single model in one chat window (or split phases into fresh windows when oversized).
2. Always update `current_persona` in [`.harness/STATUS.md`](STATUS.md) before editing target files for each phase:
   - `Coder / Implementer (coder)` before editing application code or tests
   - `Architect / Planner (architect)` before editing `PROJECT_CONTEXT.md`, `.harness/docs/**`, `.harness/tickets/**`
   - `Verifier / Runner (verifier)` before Tier 2 Phase 3 verification; reset to `Architect / Planner (architect)` as the final Phase 4 write.
3. Pause and re-plan with the user after 3 consecutive verification failures or scope conflicts.

---

## 3. Core Rules & Token Efficiency

1. **Human-in-the-Loop Git:** Never run `git commit/push/merge/rebase/cherry-pick` or `gh pr create/merge` (`guard.mjs` blocks them); output copy-ready Git Handoff Blocks following the `atomic-commit` skill.
2. **Headless CLI Verification:** Run project checks (`{{VERIFY_CMD}}`) before closing any implementation window.
3. **Browser Policy:** Controlled by `block_browser` in [`.harness/configs/workspace-config.json`](configs/workspace-config.json) (default `true` for fast headless CLI verification; set `false` when interactive browser QA is needed).
4. **Token & Tool Hygiene:**
   - Read `STATUS.md` lines `1–35` at session start.
   - Search (`git grep -n`, or `rg -n` / `Select-String` in non-Git workspaces) before narrow `read_file` slices; full reads only for files `<200` lines; batch parallel reads/edits.
   - Keep `STATUS.md` within Rolling Window K=3 (`<= 110` lines, `<= 14 KB`); archive older rows to `_archive/CHECKPOINTS_ARCHIVE.md`.

---

## 4. Five Output Scaffolding (Tier 2 Blueprint)

1. **System Impact Summary** (affected files, modules, callers, and blast radius)
2. **Database & Schema Updates** (models, migrations, constraints, indexes)
3. **API, Queue & UI Contract** (DTOs, endpoints, events, UI states)
4. **Unit & Integration Test Strategy** (happy path, boundary, security, and failure cases)
5. **Architecture & Risk Notes** (trade-offs in correctness, performance, and security)

---

## 5. On-Demand Document Map

- [`STATUS.md`](STATUS.md) — Active role/persona frontmatter & K=3 relay
- [`PROJECT_CONTEXT.md`](PROJECT_CONTEXT.md) — Stack, architecture, runtime commands, & locked decisions
- [`configs/workspace-config.json`](configs/workspace-config.json) — Persona guardrails, locked paths, & verification runners
- `skills/dev/`: [`dev-workflow.md`](skills/dev/dev-workflow.md)
- `skills/common/`: [`templates.md`](skills/common/templates.md), [`adr-template.md`](skills/common/adr-template.md), [`atomic-commit.md`](skills/common/atomic-commit.md)
