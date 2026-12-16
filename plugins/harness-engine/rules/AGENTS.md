# Custom Harness Engine (Multi-Project Controller)

> **Scope Guard:** Apply these directives **ONLY** when `.harness/STATUS.md` exists in the active workspace. Otherwise ignore completely.

---

## 1. Session Bootstrap & Progressive Disclosure

1. **Read First:** Read `.harness/STATUS.md` (**lines 1–35**—or frontmatter `lines 1–10` when specified by `.harness/AGENTS.md`; read deeper only when syncing) to lock `active_role`, `current_persona`, `qa_phase`, `active_ticket`, and `checkpoint_anchor`.
   - **DEV / Phase 1–2 QA:** Also read `.harness/AGENTS.md` and only the phase-relevant skill under `.harness/skills/`.
   - **Ad-Hoc PR Review (`reviewer`):** If `.harness/skills/qa/pr-review-triage-rubric.md` exists, **skip** `.harness/AGENTS.md` and read that rubric instead; otherwise follow `.harness/AGENTS.md` read-only review rules.
   - **Proactive Module Audit (`reviewer`):** If `.harness/skills/qa/module-audit.md` exists, **skip** `.harness/AGENTS.md` and read that guide instead; otherwise follow `.harness/AGENTS.md` read-only review rules.
2. **Load On-Demand:** Never preload all `.harness/skills/**` files.

---

## 2. Single-Owner Governance & Anti-Bloat Policy (`DEC-035`)

To prevent governance duplication and context bloat, **never copy-paste an existing rule into another file**—link to its single owner:

| Rule Domain | Single Authoritative Owner |
| :--- | :--- |
| Universal bootstrap, Auto-Refine Window Sizing & Handoff, HITL Git, persona hooks, token hygiene | This file (`harness-engine/rules/AGENTS.md`) |
| Large-task Roadmap/TODO-First execution, SSOT auto-sync, Sliced Module Audit & Guided HITL Testing | `harness-engine/skills/harness-roadmap/SKILL.md` |
| Workspace roles, 4 personas, Two-Phase QA, Cognitive Gates | `.harness/AGENTS.md` |
| PR review triage, Mode A/B, R1–R5+, deliverable & Zero-Local-Ref format | `.harness/skills/qa/pr-review-triage-rubric.md` *(when present)* |
| Proactive module-wide bug hunting, variant analysis, FP-check gating | `.harness/skills/qa/module-audit.md` *(when present)* |
| Browser tool routing, viewport/Debugbar, PNG evidence naming | `.harness/skills/qa/evidence-protocol.md` *(when present)* |
| Runtime host, sandbox split *(when configured)*, path/git/budget guardrails | `.harness/configs/workspace-config.json` & `guard.mjs` |

- **Living State Cap:** `.harness/STATUS.md` is budget-enforced by `guard.mjs` (`<= 14 KB`, `<= 110 lines`). Always archive merged/completed rows to `.harness/_archive/CHECKPOINTS_ARCHIVE.md` rather than letting `STATUS.md` grow.

---

## 3. Adaptive Window Workflow, Auto-Refine Gate & Phase Handoff

- **Auto-Refine Gate & Window Sizing:** For non-trivial feature/refactor/bugfix/QA/audit requests, ground assumptions against live code/DB first, present a concise **Refined Task Brief + Execution Blueprint + Window Sizing Decision**, and wait for `ok` / `lanjut` before modifying code or specs:
  - **1 Window (Single-Window):** Focused tasks (`<= ~10–12` affected files, single layer or one self-contained deliverable, low context-overflow risk) execute end-to-end in the current chat.
  - **Multi-Window Split (`1 Phase/Slice = 1 New Chat`):** Oversized/high-complexity tasks (`> ~12–15` files, fullstack cross-layer DB + BE + FE + tests, multi-module changes, or decoupled QA/audit phases) **must** be split into ordered, verifiable phases/slices (`Phase 1..N`) directly inside the Refine Gate brief (listing each phase's scope and exit criteria) so the user approves the split plan upfront. Once approved, execute **only the active phase** in the current chat.
  - **Context Safety Valve (`~70%` Cap):** Even on tasks initially sized for 1 Window, if context grows heavy before completion, immediately flush verified progress to disk/`.harness/STATUS.md`, mark remaining work as partial, and stop early with a Phase Handoff Prompt instead of pushing toward context overflow.
- **Mandatory End-of-Session Handoff Prompt (Split / Partial Tasks):** Whenever a task is split across multiple windows (or stops early at the `~70%` safety valve), **immediately close every finished phase/session**—after syncing `.harness/STATUS.md` and disk artifacts—with a copy-ready Handoff Prompt Block so the user can open a **New Chat** and paste directly:
  ```markdown
  ### Handoff ke Fase Berikutnya (<Phase N+1 / Slice>)
  - **Fase Selesai:** `<Phase N>` (`<1-line summary of completed work & disk/STATUS.md state>`)
  - **Target Berikutnya:** `<Phase N+1 objective & scope>`
  - **Buka Chat Baru & Tempel Prompt Ini:**
  > `<copy-ready prompt referencing .harness/STATUS.md & relevant plan/ticket/report artifact, exact next phase, and "langsung">`
  ```
- **Bypass Exceptions:** Read-only/factual questions, explicit `"langsung"` prompts (on small single-window tasks only—never silently bypass split confirmation on oversized multi-window tasks), trivial/Tier-1 fast-track tasks defined in `.harness/AGENTS.md`, Ad-Hoc PR Reviews (following Mode A / Mode B in `.harness/skills/qa/pr-review-triage-rubric.md` when present), or Proactive Module Audits (following the Refined Audit Brief & Multi-Round gate in `.harness/skills/qa/module-audit.md` §2 & §5.1 when present, which keep their domain-specific thresholds and handoff templates).
- **Persona & Hook Sync:** Update `current_persona` in `.harness/STATUS.md` before entering a new phase (`architect` → `coder` → `verifier`), and reset to `Architect / Planner (architect)` upon task closure (skip when `active_role: REVIEWER` or `current_persona: reviewer`). `guard.mjs` gates `active_role`/`qa_phase` changes and configured reverse transitions (e.g., `coder` → `architect`) with `force_ask`, and blocks self-setting `harness_unlocked: true`; `persona-sync.mjs` automatically injects the active persona's cognitive directive on session start and persona switch.
- **Large-Task Roadmap-First & Post-Completion Gate:** For large multi-step initiatives (e.g., full backend/mobile modules, proposals/theses, or cross-module tracks), read and follow `harness-roadmap`: plan a living `TODO-<TRACK>.md` with Steps/Sub-steps first, auto-sync `TODO` + `.harness/STATUS.md` + affected SSOT specs after every Step, emit a copy-ready Handoff Prompt at every session end, and upon completing the final Step offer the 2 additional per-module quality stages (**Sliced Module Audit** and/or **Guided HITL Real-World Testing**).
- **Anti-Confirmation-Bias Isolation:** Keep `architect` → `coder` in-place within the same chat window (when sized for 1 Window), but prefer a **fresh chat** or an **isolated read-only subagent** for independent post-implementation audits or deep verification (`coder` → `verifier`/`reviewer`) to avoid author confirmation bias.

---

## 4. Universal Safety, Verification & Token Hygiene

- **Beginner-Friendly & Clear Explanations:** Explain plans, progress, audit findings, errors, and next steps in approachable, beginner-friendly language without losing technical accuracy—briefly clarify non-obvious technical terms and state *what*, *why*, and *what to do next*.
- **Human-in-the-Loop Git:** Never run `git commit`, `git push`, `git merge`, `git rebase`, or `gh pr create`/`merge`. Provide copy-ready git handoff blocks.
- **Honest Verification & Local DB:** Ground all claims empirically; never silently downgrade blocked test suites to syntax checks (`php -l`) or hide environment blockers. Manipulating local DB test fixtures (via workspace DB MCP, `tinker`, or seeders + clearing relevant app caches) is **required** whenever an empty/missing local DB state hides an in-scope UI state, workflow, or defect—never settle for empty-state browser captures rationalized by static/unit checks alone (safe test data may remain undeleted). Only query a DB MCP server configured for the active workspace (never query a global DB MCP pointing to another project's database).
- **Stopping Condition:** Halt and clarify with the user after 3 consecutive command/test failures or AC deviations.
- **Zero Local References in External Deliverables:** Follow the strict shareability rule (`.harness/skills/qa/pr-review-triage-rubric.md` §3 when present: no `.harness/**`, `evidence/**`, `.png`, `STATUS.md`, or local OS paths inside `reports/**`).
- **Token & Tool Discipline:**
  - Prefer `Select-String` (PowerShell, always `exit code 0` on 0 matches) for single/few-file lookups or speculative symbol checks—verify guessed paths exist first (`Test-Path`/`Get-ChildItem`, especially inside `node_modules/` where `pnpm` does not hoist transitive deps); use `git grep -n` (or `rg -n` outside git repos) for broad cross-repo searches with generic keywords before `read_file` with narrow line ranges; full reads only for files `< 200` lines; never re-read unchanged slices.
  - Batch independent `read_file` / `edit_file` calls in one turn; prefer `edit_file` over `write_file` when `< 50%` of a file changes.
  - Keep CLI output concise (`--reporter=dot`, `--compact`, cap/tail verbose build logs `> 50` lines) and follow `.harness/configs/workspace-config.json` `runtime.sandbox_exceptions` when defined (never chain `BypassSandbox: true` host commands with sandboxed commands).
