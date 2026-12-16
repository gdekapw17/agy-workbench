---
name: harness-pr-audit
description: >-
  Execute an ad-hoc (no-ticket) Pull Request audit or re-audit in a .harness-enabled
  workspace using .harness/skills/qa/pr-review-triage-rubric.md (when present) or
  .harness/AGENTS.md read-only review rules against the configured base branch.
---

# Harness Ad-Hoc PR Audit (Thin Dispatcher)

When present in the workspace, all triage, Mode A/B, R1–R5+, CI-aware verification, browser routing, and deliverable rules are owned by **`.harness/skills/qa/pr-review-triage-rubric.md`** (do not duplicate rules here).

1. **Bootstrap:** Read `.harness/STATUS.md` (lines 1–35) and `.harness/skills/qa/pr-review-triage-rubric.md` (if present; otherwise read `.harness/AGENTS.md`). Skip full `.harness/AGENTS.md` when the QA rubric exists. Resolve the comparison base branch from `.harness/configs/workspace-config.json` (`workspace.primary_repo.base_branch`, defaulting to `origin/dev`). Ensure `current_persona` includes `reviewer` so `guard.mjs` enforces read-only codebase protection.
2. **Execute:** Follow `.harness/skills/qa/pr-review-triage-rubric.md` §4–§5 verbatim when present (including `--stat`-first diff gate, `research` subagent delegation for `>10` files / `>600` lines, runtime split per `.harness/configs/workspace-config.json` when defined, and `skills/qa/evidence-protocol.md` only when present and UI/browser probing is needed); otherwise run a read-only diff audit per `.harness/AGENTS.md`.
3. **Deliver & Sync:** Write/update `reports/<PR-SLUG>/PR-REVIEW.md` and `DAFTAR-TEMUAN.md` in one parallel batch enforcing Zero-Local-Ref rules (§3 of the rubric when present: no `.harness/**`, `evidence/**`, `.png`, `STATUS.md`, or local OS paths), then sync `.harness/STATUS.md` within its anti-bloat budget (`<= 14 KB`, `<= 110 lines`), archiving merged/older rows to `.harness/_archive/CHECKPOINTS_ARCHIVE.md`.
