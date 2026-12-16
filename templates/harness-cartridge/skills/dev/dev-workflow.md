# Developer Operational Workflow (`skills/dev/dev-workflow.md`)

> Single Source of Truth (SSOT) for feature development lifecycle and harness phase gating in **{{PROJECT_NAME}}**.
> Always apply the `senior-dev-minimalism` skill (layered with any workspace `.agents/skills/*-guardrails/SKILL.md`) before proposing architecture or editing code.

---

## 1. 2-Tier Adaptive Routing

- **Tier 1 (Fast-Track):** Minor UI tweaks, 1–2 file fixes (`<50` lines) not touching DB schemas, core business/security logic, or public contracts, OR explicit `"langsung"` prompts. Switch `current_persona` to `Coder / Implementer (coder)`, implement + verify headless, then reset to `Architect / Planner (architect)`.
- **Tier 2 (Full 4-Phase Lifecycle + Auto-Refine Gate):** New features, schema/API changes, security/core logic, or `>2` modules. Execute sequentially:

```mermaid
graph LR
    D1["Phase 1: Architect & Spec (architect)"] --> D2["Phase 2: Implement & Test (coder)"]
    D2 --> D3["Phase 3: Verify & Audit (verifier)"]
    D3 --> D4["Phase 4: Git Handoff & Sync (verifier -> architect)"]
```

---

## 2. Phase 1: Architect & Spec (`architect`)

1. Inspect `.harness/STATUS.md` (lines 1–35), `.harness/PROJECT_CONTEXT.md`, and affected source files/callers.
2. Output a **Refined Task Brief + 5 Output Scaffolding Blueprint + Window Sizing Decision** (`1 Window` vs `Multi-Window Split`).
3. Wait for explicit user approval (`ok` / `lanjut`) before writing code.

## 3. Phase 2: Implementation & Tests (`coder`)

1. Update `current_persona` in `.harness/STATUS.md` to `Coder / Implementer (coder)`.
2. Implement the smallest complete, safe change following `senior-dev-minimalism` (zero speculative boilerplate, strict anti-AI-slop comments).
3. Add focused unit/integration tests covering happy path, boundaries, security/ownership, and regression cases.

## 4. Phase 3: Verification & SSOT Audit (`verifier`)

1. Update `current_persona` in `.harness/STATUS.md` to `Verifier / Runner (verifier)`.
2. Run the project's full verification command (`{{VERIFY_CMD}}`).
3. Audit the diff in strict priority order: **Correct -> Safe -> Holds under load -> Tested -> Fast -> Lean**.
   - For critical multi-module or security/schema changes, delegate an independent read-only diff audit to the `research` subagent (zero author confirmation bias).
4. If fixes are required, transition back to `coder` (or `architect` for redesign), fix, and re-verify (halt and clarify after 3 consecutive failures).

## 5. Phase 4: Git Handoff & Status Sync

1. Never execute `git commit`, `git push`, `git merge`, `git rebase`, or `gh pr create` autonomously.
2. Provide a clean copy-ready **Git Handoff Block** (explicit staging, Conventional Commits, zero internal harness/roadmap IDs).
3. Update `.harness/STATUS.md` (keep Rolling Window K=3, archive older rows to `_archive/CHECKPOINTS_ARCHIVE.md`) and reset `current_persona` to `Architect / Planner (architect)`.
4. If the task is split across multiple windows, emit the mandatory **Next-Phase Handoff Prompt**.
