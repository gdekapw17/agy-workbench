# agy-workbench

Portable **Google Antigravity** plugin suite, project harness cartridge templates, and bootstrap scripts for consistent engineering workflows across machines.

## What's Inside

```text
agy-workbench/
├── install.ps1                          # Link (Junction) or copy plugins into ~/.gemini/config/plugins/
├── init-harness.ps1                     # Scaffold .harness/ + .agents/ into any target repo
├── plugins/
│   ├── harness-engine/                  # Multi-project persona sync, PreToolUse guardrails, & harness skills
│   ├── dev-engineering-kit/             # Senior-dev minimalism, anti-AI-slop comments, & clean Conventional Commits
│   └── academic-docx-kit/               # Indonesian thesis/proposal DOCX builder, IEEE auditor, & Mendeley Cite v3 tools
├── templates/
│   ├── harness-cartridge/               # Reusable .harness/ starter (AGENTS.md, STATUS.md, configs, skills)
│   ├── workspace-agents/                # Reusable .agents/ workspace marker & project guardrail skill template
│   └── global-config/                   # Secret-free mcp_config.template.json
└── docs/
    └── NEW-MACHINE-SETUP.md             # Full step-by-step playbook for fresh machine setup
```

## Bundled Plugins

| Plugin | Version | Provides |
| :--- | :--- | :--- |
| **`harness-engine`** | `1.3.0` | Auto-activates when `.harness/STATUS.md` exists. Injects persona framing (`SessionStart`/`PreInvocation` via `persona-sync.mjs`), enforces path/role/git/budget guardrails (`PreToolUse` via `guard.mjs`), and ships `harness-bootstrap`, `harness-session`, `harness-roadmap` (Roadmap/TODO-first, SSOT auto-sync, Sliced Module Audit & Guided HITL Testing), `harness-pr-audit`, and `harness-module-audit` skills. |
| **`dev-engineering-kit`** | `1.2.0` | Universal coding & UI standards (`senior-dev-minimalism` Ponytail v5 decision ladder, trust-boundary safety, strict anti-AI-slop comments, 6-step code review order; `ui-craft-apple` Apple Fluid Interface Design + Anti-AI-Slop UI craft), beginner-friendly & technically clear explanation rules, and clean public-facing Conventional Commits (`atomic-commit` + global rule). |
| **`academic-docx-kit`** | `1.0.0` | Indonesian thesis/proposal Markdown-to-DOCX workflow (`ta-docx-proposal`): STIKOM Bali campus template, readability & IEEE citation audit (`audit_proposal.py`), clean OOXML + live Mendeley Cite v3 injection (`build_docx.py`), and read-only advisor comment reader (`read_docx.py`). |

## Quick Start (Windows PowerShell)

### 1. Install Plugins into Antigravity

Default mode creates **Directory Junctions** inside `%USERPROFILE%\.gemini\config\plugins\`, so `git pull` in `agy-workbench` updates all installed plugins automatically without re-running the installer. Any pre-existing plugin folder is backed up to `%USERPROFILE%\.gemini\config\plugins-backup\<timestamp>\` before replacement.

```powershell
# Default: Directory Junction mode (recommended)
.\install.ps1

# Alternative: Standalone file copy mode
.\install.ps1 -Mode Copy

# Install specific plugins only
.\install.ps1 -Plugins harness-engine,dev-engineering-kit
```

After installing:
1. Restart or reload Antigravity so new local plugin directories are discovered.
2. Open **Customizations → Plugins** in Antigravity and enable `harness-engine`, `dev-engineering-kit`, and `academic-docx-kit`.

> Never hand-edit `%USERPROFILE%\.gemini\config\config.json`; toggle plugins directly in Antigravity's UI.

### 2. Bootstrap a Project with `.harness/`

Use `init-harness.ps1` to scaffold `templates/harness-cartridge/` and `templates/workspace-agents/` into any new or existing repository with automatic placeholder substitution (`{{PROJECT_NAME}}`, `{{PRIMARY_REPO}}`, `{{BASE_BRANCH}}`, `{{VERIFY_CMD}}`, `{{TOPOLOGY}}`, `{{PROJECT_SLUG}}`, `{{TODAY_DATE}}`).

```powershell
# Default: Junction-Isolated topology (keeps .harness/ in a sibling <repo>-harness folder and updates .gitignore)
.\init-harness.ps1 `
  -TargetRepo "D:\Documents\my-app" `
  -ProjectName "MyApp" `
  -BaseBranch "main" `
  -VerifyCmd "npm test"

# Team-shared: In-Repo topology (stores .harness/ directly inside the repository)
.\init-harness.ps1 `
  -TargetRepo "D:\Documents\my-app" `
  -ProjectName "MyApp" `
  -VerifyCmd "pnpm test" `
  -InRepo
```

#### `init-harness.ps1` Parameters

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `-TargetRepo` | *(required)* | Path to the target application repository (created if it does not exist). |
| `-ProjectName` | Target folder name | Human-readable project name (`{{PROJECT_NAME}}`) and derived ticket prefix (`{{PROJECT_SLUG}}`). |
| `-PrimaryRepo` | Target folder name | Repository identifier (`{{PRIMARY_REPO}}`) and sibling harness prefix (`<PrimaryRepo>-harness`). |
| `-BaseBranch` | `main` *(or `local (non-Git)`)* | Default Git base branch (`{{BASE_BRANCH}}`); auto-switches to `local (non-Git)` when no `.git` folder exists. |
| `-VerifyCmd` | Auto-detected per stack | Headless verification command (`{{VERIFY_CMD}}`); auto-detects Laravel (`php artisan test`), PHP, Python (`pytest`), Go, Flutter, pnpm, or npm when omitted. |
| `-HarnessDir` | `..\<PrimaryRepo>-harness` | Custom physical path for the cartridge in Junction-Isolated mode. |
| `-InRepo` | `false` | Store `.harness/` inside the repository and leave `.gitignore` untouched. |
| `-Force` | `false` | Replace an existing `.harness/` or sibling harness folder and overwrite existing `.agents/` template files. |

## Verification & Self-Tests

Run the `harness-engine` hook guardrail test suite directly with Node.js:

```powershell
node .\plugins\harness-engine\hooks\guard.test.mjs
```

## Security & Secret Hygiene

- Never commit real API keys, tokens, `.env` files, `config.json`, or `mcp_config.json`.
- Use [`templates/global-config/mcp_config.template.json`](templates/global-config/mcp_config.template.json) as a reference and inject secrets locally via environment variables.

## New Machine Playbook

For complete fresh-machine setup instructions (prerequisites, MCP template setup, plugin activation, and troubleshooting), see [`docs/NEW-MACHINE-SETUP.md`](docs/NEW-MACHINE-SETUP.md).
