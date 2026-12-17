# New Machine Setup Playbook

Step-by-step guide to restore your **Google Antigravity** plugins, guardrails, MCP templates, and project harness workflow on a fresh machine.

---

## 1. Prerequisites

| Tool | Required Version | Used By |
| :--- | :--- | :--- |
| **Git** | 2.40+ | Cloning `agy-workbench` and target repositories |
| **Node.js** | 20+ (LTS recommended) | `harness-engine` hooks (`guard.mjs`, `persona-sync.mjs`) and `npx` MCP servers |
| **PowerShell** | Windows PowerShell 5.1 or PowerShell 7+ | `install.ps1` and `init-harness.ps1` |
| **Google Antigravity** | Latest | Plugin host, rules, skills, and hook runner |
| **Python + `python-docx`** *(optional)* | Python 3.10+ | `academic-docx-kit` scripts (`pip install python-docx`) |

Verify core runtimes:

```powershell
git --version
node --version
python --version
```

---

## 2. Clone `agy-workbench`

Clone this repository into a stable permanent path (for example `D:\Documents\agy-workbench`), because default Junction mode links directly to this folder:

```powershell
git clone https://github.com/<your-username>/agy-workbench.git D:\Documents\agy-workbench
cd D:\Documents\agy-workbench
```

Run the built-in `harness-engine` hook tests to verify Node.js hook execution works on this machine:

```powershell
node .\plugins\harness-engine\hooks\guard.test.mjs
```

---

## 3. Install Plugins into Antigravity

Run `install.ps1` from the repository root:

```powershell
# Recommended: Directory Junction mode (no Admin required on Windows)
.\install.ps1
```

What `install.ps1` does:
- Creates `%USERPROFILE%\.gemini\config\plugins\` if it does not exist.
- Links `harness-engine`, `dev-engineering-kit`, and `academic-docx-kit` via Directory Junctions.
- If an existing folder with the same plugin name is already present, moves it safely to `%USERPROFILE%\.gemini\config\plugins-backup\<yyyyMMdd-HHmmss>\` before linking (outside `plugins/` so Antigravity never loads backup copies).
- If a plugin is already linked to the exact same source path, skips it cleanly (`Already linked`).

If you prefer standalone copies instead of junctions (for example, on a temporary machine where you plan to delete the cloned repo afterward):

```powershell
.\install.ps1 -Mode Copy
```

> **Execution Policy note:** If PowerShell blocks local scripts on a fresh Windows install, run once with:
> `powershell -ExecutionPolicy Bypass -File .\install.ps1`

Verify the installed plugin links:

```powershell
Get-ChildItem "$env:USERPROFILE\.gemini\config\plugins" | Select-Object Name, LinkType, Target
```

---

## 4. Activate the 3 Plugins in Antigravity

Newly added local plugin directories start **disabled** in Antigravity and may require an app restart to appear in the registry.

1. **Restart or reload Antigravity** after running `.\install.ps1`.
2. Open **Customizations → Plugins** (or run `/plugin` in chat).
3. Enable all three plugins:
   - **`harness-engine`** (*Custom Harness Engine*) — activates automatically in workspaces with `.harness/STATUS.md` and provides Roadmap/TODO-first execution, SSOT auto-sync, Sliced Module Audit, and Guided HITL Testing (`harness-roadmap`).
   - **`dev-engineering-kit`** (*Dev Engineering Kit*) — universal senior-dev minimalism, Apple Fluid Interface & Anti-AI-Slop UI craft (`ui-craft-apple`), beginner-friendly clear explanations, & clean Conventional Commits rules.
   - **`academic-docx-kit`** (*Academic Thesis & DOCX Kit*) — enable when working on thesis/proposal DOCX files (leave disabled when not needed to keep skill lists lean).
4. **Do not hand-edit `%USERPROFILE%\.gemini\config\config.json`**; always toggle plugin state through Antigravity's UI.

---

## 5. Optional: Python Dependencies for `academic-docx-kit`

If you plan to use `build_docx.py`, `audit_proposal.py`, `read_docx.py`, or `prepare_template.py`:

```powershell
pip install python-docx
```

---

## 6. Optional: Global MCP Server Configuration

[`templates/global-config/mcp_config.template.json`](../templates/global-config/mcp_config.template.json) provides a clean, secret-free template for common MCP servers (`github`, `playwright`, `postgres-local`).

1. Set required credentials in your local user environment variables (never inside git-tracked files):
   - `GITHUB_PERSONAL_ACCESS_TOKEN`
   - `PG_USER`, `PG_PASSWORD`, `PG_DATABASE` (only if using `postgres-local`)
2. Copy the needed server entries into Antigravity's MCP configuration via the Antigravity MCP Settings UI.

> **Workspace DB guardrail:** Only query a Postgres MCP server configured for the currently active project database — never point a global DB MCP at another project's database.

---

## 7. Bootstrap a Project Repository

### New Project (Junction-Isolated — Default)

Keeps `.harness/` in a sibling `<repo>-harness` folder and adds `.harness/` and `.agents/` to `.gitignore`:

```powershell
D:\Documents\agy-workbench\init-harness.ps1 `
  -TargetRepo "D:\Documents\my-new-app" `
  -ProjectName "MyNewApp" `
  -BaseBranch "main" `
  -VerifyCmd "npm test"
```

### Team-Shared Project (In-Repo)

Stores `.harness/` directly inside the target repository without touching `.gitignore`:

```powershell
D:\Documents\agy-workbench\init-harness.ps1 `
  -TargetRepo "D:\Documents\team-app" `
  -ProjectName "TeamApp" `
  -VerifyCmd "pnpm test" `
  -InRepo
```

### Existing Project with Separate Private Harness Repo

If you already cloned both `my-app` and `my-app-harness` side by side on the new machine, recreate the junction directly:

```powershell
New-Item -ItemType Junction `
  -Path "D:\Documents\my-app\.harness" `
  -Target "D:\Documents\my-app-harness"
```

### Post-Bootstrap Checklist

1. Open the target repository in Antigravity.
2. Fill in `.harness/PROJECT_CONTEXT.md` (tech stack, layout, domain invariants).
3. Adjust `roles.DEV.target_writable_paths` and `verification_runners` in `.harness/configs/workspace-config.json`.
4. Rename `.agents/skills/project-guardrails/SKILL.example.md` to `.agents/skills/<project>-guardrails/SKILL.md` and document project-specific non-negotiables.
5. Start a new chat — `persona-sync.mjs` should inject `[Harness Persona Active] Architect / Planner (architect)` automatically.

---

## 8. Keeping Plugins Updated Across Machines

Because Junction mode links directly into your `agy-workbench` checkout, updating plugins on any machine is a single command:

```powershell
cd D:\Documents\agy-workbench
git pull
```

If you installed using `-Mode Copy`, re-run `.\install.ps1 -Mode Copy` after pulling updates.

---

## 9. macOS / Linux Notes

The plugin packages (`plugins/*`) and templates (`templates/*`) are cross-platform. On macOS or Linux, link plugins with `ln -s` into `~/.gemini/config/plugins/`:

```bash
mkdir -p ~/.gemini/config/plugins
for p in harness-engine dev-engineering-kit academic-docx-kit; do
  ln -sfn "$PWD/plugins/$p" "$HOME/.gemini/config/plugins/$p"
done
```

---

## 10. Troubleshooting

| Issue | Resolution |
| :--- | :--- |
| **PowerShell blocks `.ps1` execution** | Run `powershell -ExecutionPolicy Bypass -File .\install.ps1` or set `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| **Newly installed plugins do not appear in Antigravity** | Fully quit and reopen Antigravity so it rescans `%USERPROFILE%\.gemini\config\plugins\`. |
| **Hooks fail or do not trigger** | Ensure `node` is on `PATH` and run `node .\plugins\harness-engine\hooks\guard.test.mjs` to verify hook runtime. |
| **`.harness/` not detected on Windows** | Confirm `.agents/rules/harness-active.md` exists in the workspace (directory junctions can be skipped by recursive globs without this marker). |
| **`academic-docx-kit` fails with `No module named 'docx'`** | Run `pip install python-docx` in the active Python environment. |
