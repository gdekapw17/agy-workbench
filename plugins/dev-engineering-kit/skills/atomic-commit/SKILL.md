---
name: atomic-commit
description: >-
  Standard for Conventional Commits, public-facing commit hygiene, explicit
  file staging, credential protection, and copy-ready Human-in-the-Loop Git
  Handoff Blocks across any software repository.
---

# Atomic Commits & Git Handoff Protocol (`atomic-commit`)

Use this skill when preparing git commits, splitting changes into atomic commits, writing PR descriptions, or presenting copy-ready Git Handoff Blocks to the user.

## 1. Conventional Commits Standard

```text
<type>(<scope>): <imperative lowercase summary>

[optional body explaining WHAT changed and WHY for external maintainers]
```

### Allowed Commit Types

| Type       | Usage                                                 | Example                                                                   |
| :--------- | :---------------------------------------------------- | :------------------------------------------------------------------------ |
| `feat`     | New functional capability                             | `feat(auth): add JWT login, password update, and rate limiting`           |
| `fix`      | Bug fix in application logic, UI, or build            | `fix(ocr): normalize date parsing and sanitize merchant names`            |
| `test`     | Unit, integration, or regression tests                | `test(billing): add boundary rounding and cross-tenant isolation tests`   |
| `refactor` | Code restructuring without changing external behavior | `refactor(queue): isolate receipt download into retryable worker adapter` |
| `docs`     | Public repository documentation (`README.md`, guides) | `docs(readme): document local database setup and test commands`           |
| `chore`    | Build config, dependencies, linting, or migrations    | `chore(prisma): add invoice metadata columns and cascade constraints`     |

## 2. Public-Facing Hygiene & Security

1. **Zero Internal References:** Never include roadmap/phase/window/sprint labels, internal ticket/checkpoint/decision IDs, `.harness/` paths, or agent persona names in commit subjects, bodies, or footers.
2. **Concise Subject (`<= 72` chars):** Summarize the core capability or fix; move extra technical detail to `-m "<body...>"` or split independent concerns into separate atomic commits.
3. **Explicit Staging Only:** Never run `git add .` or `git add -A`. Always list explicit file paths.
4. **Never Stage Secrets or Local Governance:** Exclude `.env`, `.env.*` (except `.env.example`), auth/session folders, `*.pem`, `*.key`, `*.keystore`, `*.jks`, `.harness/`, `.agents/`, `.vscode/`, and build outputs.
5. **Human-in-the-Loop Git:** Present copy-ready command blocks for the user to run rather than running `git commit` or `git push` autonomously.

## 3. Copy-Ready Git Handoff Block Template

```bash
# 1. Inspect working tree
git status

# 2. Stage files explicitly
git add path/to/file1 path/to/file2

# 3. Create an atomic Conventional Commit
git commit -m "feat(scope): add concise imperative summary" -m "Optional technical context explaining what changed and why."

# 4. Push to remote
git push origin main
```
