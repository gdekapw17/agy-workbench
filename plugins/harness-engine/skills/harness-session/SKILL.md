---
name: harness-session
description: >-
  Run a structured multi-phase ticket, feature, bugfix, or QA verification session in a
  .harness-enabled workspace using Auto-Refine Gate (1-Window vs. Multi-Window phase split),
  .harness/STATUS.md state synchronization, and end-of-session phase handoff prompts.
---

# Harness Adaptive-Window Session Runner (Thin Dispatcher)

Workspace roles, Two-Phase QA rules, and runtime runners are owned by **`.harness/AGENTS.md`** and **`.harness/configs/workspace-config.json`**; universal Window Sizing & Handoff rules are owned by **`harness-engine/rules/AGENTS.md` §3**.

1. **Bootstrap:** Read `.harness/STATUS.md` (lines 1–35), `.harness/AGENTS.md`, and only the phase-relevant guide under `.harness/skills/`. For large multi-step modules, proposals, or tracks, also load **`harness-roadmap`** to drive Roadmap/TODO-First execution, SSOT auto-sync, and Post-Completion Audit/HITL gating.
2. **Auto-Refine Gate & Window Sizing:** Ground requirements against live code/DB (`git grep`, `read_file`, `research`, DB MCP), present a concise **Refined Task Brief + Execution Blueprint + Window Sizing decision** (`1 Window` vs. `Multi-Window` phased split with `Phase 1..N` map), and wait for `ok` / `lanjut` unless `"langsung"` was specified (never bypass split confirmation on large multi-window tasks).
3. **Execute Sequentially:** Update `current_persona` in `.harness/STATUS.md` (`coder` / `verifier`) before phase writes so `guard.mjs` enforces path boundaries. Never switch `active_role` or escalate `qa_phase` (`1` → `2`) without explicit user approval. If split into multiple windows, execute **only the active phase** in this chat (or stop early at the `~70%` context safety valve).
4. **Verify, Close & Handoff:** Run checks per `.harness/configs/workspace-config.json` (applying `runtime.sandbox_exceptions` when defined), save deliverables under `.harness/reports/` (zero local/internal file references, per `pr-review-triage-rubric.md` §3 when present), sync `.harness/STATUS.md` within its anti-bloat budget (`<= 14 KB`, `<= 110 lines`), reset `current_persona` to `Architect / Planner (architect)` (unless `REVIEWER`), output a copy-ready Git Handoff Block if applicable, and **if the task is split across windows (or paused partially), immediately emit the copy-ready Phase Handoff Prompt Block** for the next phase in a New Chat.
