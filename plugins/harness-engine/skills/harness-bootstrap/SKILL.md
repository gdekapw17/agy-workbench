---
name: harness-bootstrap
description: >-
  Bootstrap a new project workspace with the complete .harness/ cartridge
  (AGENTS.md, STATUS.md, PROJECT_CONTEXT.md, workspace-config.json, common & dev
  skills) and .agents/ workspace marker so harness-engine activates immediately.
---

# Harness Bootstrap (`harness-bootstrap`)

Use this skill when the user wants to enable the **Custom Harness Engine** workflow in a new or existing repository that does not yet have `.harness/STATUS.md`.

## 1. Choose Topology

Ask or confirm the preferred cartridge topology:

1. **Junction-Isolated (Recommended for solo / private governance):** Store living harness files in a sibling folder (e.g., `../<project>-harness/`) and link `.harness/` into the project via a directory junction (Windows `New-Item -ItemType Junction`) or symlink (macOS/Linux `ln -s`), then add `.harness/` and `.agents/` to the project's `.gitignore`. Keeps internal governance, tickets, and reports out of the public application repository.
2. **In-Repo (Team-shared governance):** Place `.harness/` and `.agents/` directly inside the repository root and commit them alongside application code.

## 2. Fast Bootstrap via CLI (`init-harness.ps1`)

If `agy-workbench` is cloned locally (for example at `D:\Documents\agy-workbench`), run the bootstrapper script:

```powershell
# Junction-isolated (default)
D:\Documents\agy-workbench\init-harness.ps1 -TargetRepo "D:\Documents\my-new-app" -ProjectName "MyNewApp"

# Or in-repo
D:\Documents\agy-workbench\init-harness.ps1 -TargetRepo "D:\Documents\my-new-app" -ProjectName "MyNewApp" -InRepo
```

## 3. Manual / Agent-Driven Tailoring Checklist

After copying the cartridge template (`templates/harness-cartridge/` + `templates/workspace-agents/`), tailor these 4 project-specific files before starting feature work:

1. **`.harness/configs/workspace-config.json`:**
   - Replace `{{PROJECT_NAME}}`, `{{PRIMARY_REPO}}`, and `{{BASE_BRANCH}}`.
   - Update `roles.DEV.target_writable_paths` (e.g., `src/**`, `apps/**`, `packages/**`, `tests/**`) and `verification_runners` (`build`, `typecheck`, `lint`, `test`) to match the repository's actual stack.
   - Set `block_browser: true` (headless default) or `false` (if UI/E2E browser verification is desired).
2. **`.harness/AGENTS.md`:**
   - Update the Persona Access Matrix paths, CLI verification commands, and 5 Output Scaffolding fields to match the repository's stack.
3. **`.harness/PROJECT_CONTEXT.md` & `.harness/STATUS.md`:**
   - Fill in tech stack, architecture, local runtime commands, and set initial `active_role: DEV`, `current_persona: Architect / Planner (architect)`.
4. **`.agents/rules/harness-active.md` & `.agents/skills/<project>-guardrails/SKILL.md`:**
   - Keep `harness-active.md` so Antigravity always detects `.harness/` even across directory junctions.
   - Put project-specific non-negotiable domain guardrails (auth rules, compliance, precision requirements) in `.agents/skills/<project>-guardrails/SKILL.md` so they layer cleanly on top of the global `senior-dev-minimalism` skill.

## 4. Verification

1. Confirm `.harness/STATUS.md` exists and parses cleanly (`<= 110` lines, `<= 14 KB`).
2. Confirm `.harness/configs/workspace-config.json` is valid JSON.
3. Start a new chat or next turn — `persona-sync.mjs` should inject `[Harness Persona Active] Architect / Planner (architect)` automatically.
