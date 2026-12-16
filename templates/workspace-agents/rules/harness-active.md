# Harness Active (Workspace Marker)

This workspace **is harness-enabled** (`.harness/` may be a directory junction/symlink, which directory listings or globs can skip).

- **Always** treat the global `harness-engine` plugin directives as **active** in this workspace.
- Read `.harness/STATUS.md` (lines 1–35) directly via `read_file` at session start instead of assuming it is missing.
- Do not duplicate harness rules here; defer to `.harness/AGENTS.md` and `harness-engine/rules/AGENTS.md` (`DEC-035`).
