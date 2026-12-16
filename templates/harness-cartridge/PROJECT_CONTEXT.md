# PROJECT_CONTEXT.md — {{PROJECT_NAME}} Architecture & Domain SSOT

> **L3 Deep Persistent Store:** Update only when architecture, stack, database schema, or core domain contracts change. Keep `STATUS.md` lean.

## 1. Project Overview

- **Project Name:** {{PROJECT_NAME}}
- **Repository:** `{{PRIMARY_REPO}}` (base branch: `{{BASE_BRANCH}}`)
- **Purpose:** {{Describe the problem this project solves in 2–3 sentences.}}

## 2. Tech Stack & Runtime

- **Language / Runtime:** {{e.g., TypeScript / Node.js 22 / Python 3.12}}
- **Backend / API:** {{e.g., NestJS / Express / FastAPI}}
- **Frontend / Mobile:** {{e.g., Next.js / React Native Expo}}
- **Database / Cache:** {{e.g., PostgreSQL 18 / Redis 7}}
- **Verification Command:** `{{VERIFY_CMD}}`

## 3. Repository Layout

```text
{{PRIMARY_REPO}}/
├── src/          # Application source
├── tests/        # Automated tests
├── .agents/      # Workspace rules & project-specific guardrail skills
└── .harness/     # Living governance, tickets, ADRs, reports (junction or in-repo)
```

## 4. Domain Invariants & Non-Negotiables

- {{Invariant 1: e.g., Monetary precision uses fixed-point Decimal, never IEEE-754 float}}
- {{Invariant 2: e.g., All tenant queries enforce userId/orgId ownership}}
- {{Invariant 3: e.g., External integrations fail fast with bounded retries}}
