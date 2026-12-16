---
name: harness-module-audit
description: >-
  Run a proactive, read-only bug and health audit on an existing module or domain
  (without a PR diff or feature ticket) in a .harness-enabled workspace using
  .harness/skills/qa/module-audit.md (when present) or .harness/AGENTS.md read-only rules.
---

# Harness Proactive Module Bug Audit (Thin Dispatcher)

When present in the workspace, all module scoping, Mode A/B gating, 4-phase context/sweep/variant/FP-check rules, and deliverable formats are owned by **`.harness/skills/qa/module-audit.md`** (do not duplicate rules here). Severity tiers and Zero-Local-Ref rules remain owned by **`.harness/skills/qa/pr-review-triage-rubric.md`** when present.

1. **Bootstrap:** Read `.harness/STATUS.md` (lines 1–35) and `.harness/skills/qa/module-audit.md` (if present; otherwise read `.harness/AGENTS.md`). Skip full `.harness/AGENTS.md` when `module-audit.md` exists. Ensure `current_persona` includes `reviewer` so `guard.mjs` enforces read-only codebase protection.
2. **Execute (Refined Brief Split Gate + Multi-Round `R1`–`R5+`):** Follow `.harness/skills/qa/module-audit.md` §2–§3 & §5 verbatim when present: run Phase 1 Recon (`research` subagent `flash` for `> 12` files) and present the **Refined Audit Brief** proposing single `R1` (`<= 25` files) or vertical slices **`R1-1..R1-N`** (`> 25` files, `<= 15–20` files/slice) — always pause for user confirmation on `> 25` files before running `R1-1`. Execute max 1 slice/round per chat (`R1-1..R1-N`, `R2`, `R3`/`R5+`, `R4+`; checkpoint early at `~70%` context) respecting `.harness/configs/workspace-config.json` `runtime.sandbox_exceptions` and `.harness/skills/qa/evidence-protocol.md` when UI probing is needed.
3. **Deliver, Sync & Handoff:** Write/update `.harness/reports/<AUDIT-SESSION>/MODULE-AUDIT.md` (executive overview + Slice Tracker + coverage map) and one copy-paste-ready GitHub Issue file per confirmed finding under `.harness/reports/<AUDIT-SESSION>/issues/<NN>-<slug>.md` in one parallel batch enforcing Zero-Local-Ref rules, sync `.harness/STATUS.md` (`<= 14 KB`, `<= 110 lines`), and **always emit a copy-ready Handoff Prompt Block** (§5.1) for the next session (`R1-2`, ..., `R2`, `R3`, `R4+`).
