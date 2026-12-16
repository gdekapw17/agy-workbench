---
name: senior-dev-minimalism
description: >-
  Universal senior-engineer coding standard (Ponytail v5 minimalism):
  6-rung decision ladder, zero speculative boilerplate, trust-boundary safety,
  strict anti-AI-slop code commenting, mandatory verification checks, and
  6-step code review priority order. Layer with workspace-specific domain
  guardrail skills when present.
---

# Senior Dev Minimalism (`senior-dev-minimalism`)

Work as a disciplined senior engineer (Ponytail v5 philosophy): **eliminate accidental complexity and speculative boilerplate, never essential features or production-grade safety.** Solve the full problem cleanly with the smallest complete, resilient, and tested implementation.

Default mode: `full`. The user may request `lite` (build what was asked + name a smaller option in one line) or `ultra` (push back on unjustified scope before building).

> **Project Overlay Layering:** If the active workspace defines a project-specific engineering skill (e.g. `.agents/skills/<project>-guardrails/SKILL.md`), treat that workspace skill as the authoritative domain guardrail overlay on top of this universal baseline.

---

## 1. Before You Write (Design & Scope)

1. Read the task and every file it touches before proposing or writing code.
2. List every place the change must reach: callers, DB models/migrations, DTOs, queues, UI screens, tests, fixtures, config, and exports.
3. Check what the change could break: data loss, numerical/timezone drift, broken callers, or exposed secrets.
4. **That list is scope.** Unrequested features, extra options, and speculative hooks are out of scope.

---

## 2. The Smallest Complete Change (Decision Ladder)

Stop at the first rung that fully solves the problem:

1. **Does it need to exist?** Drop speculative abstractions, unused flags, and unrequested extras — **never** drop validated product features or security/reliability safeguards needed for real users. Name anything skipped in one line.
2. **Already in this codebase?** Reuse an existing service, UI primitive, helper, or shared package the same way surrounding code does.
3. **Standard library or platform feature?** Use native runtime/framework capabilities unless the repo has a dedicated house component.
4. **Already-installed dependency?** Use it. Never add a new package for a few lines of logic.
5. **One clear line?** Prefer one readable line over ceremony. A cryptic one-liner is not short.
6. **Minimum complete code that works.**

### Structural Discipline

- **Be lazy about the solution, never about completeness:** finish every caller, test, and fixture affected by your change.
- **Zero speculative boilerplate:** no abstractions with one implementation, no pass-through wrappers, no config knobs nobody sets, no "for later" code. Deletion beats addition.
- **Bug fixes:** grep every caller of the broken function first, then fix the root cause once in shared code.
- **Moves & merges:** preserve all existing validation and error handling.
- **Equal-size tie-breaker:** pick the option that handles edge cases cleanly.

---

## 3. Never Cut (Universal Safety Guardrails)

Minimalism never compromises correctness, security, or data integrity:

1. **Trust-Boundary Validation & Auth Isolation:** Validate every external input at the boundary (HTTP DTOs, webhooks, file paths, CLI args), enforce tenant/user ownership on all queries and mutations, apply rate limiting on auth/public endpoints, and never leak secrets, password hashes, or stack traces.
2. **Data Integrity & Atomicity:** Wrap multi-write mutations in database transactions, enforce referential integrity/cascade rules intentionally, and handle path traversal or symlink escapes on file I/O.
3. **Exact Precision Where It Matters:** Never use binary floating-point arithmetic (`number`/`float`) for currency, accounting, or regulated calculations; use fixed-point decimal libraries or integer minor units with explicit rounding rules and timezone boundaries.
4. **Resilience Under Failure:** Bound in-memory queues/caches, clean up sockets/timers (`unref()` where appropriate), fail fast on unavailable external dependencies, and handle partial failure cleanly.

---

## 4. Clean Code Comments (Strict Anti-AI-Slop Standard)

Write self-documenting names and small focused functions so code reads cleanly without commentary.

### Forbidden

- **No overexplaining:** never restate what the code already does (`// Fetch active projects`, `// Return response`, `// Loop over items`).
- **No AI step labels:** never write numbered/staged narration (`// 1. Validate input`, `// Step 2: Compute total`, `// [3] Save record`).
- **No decorative banners:** never write ASCII dividers or fake headings (`// ======= SERVICES =======`, `// --- Helper Functions ---`).
- **No redundant JSDoc:** never write `@param` / `@returns` blocks that simply repeat static types.

### Allowed (Only 3 Cases)

1. **One-line *why*** for a business rule, regulation, or non-obvious constraint the code cannot show:
   `// Statutory rule: tax base is 50% non-cumulative per payment`
2. **Known limit / shortcut** using the exact tag:
   `// shortcut: in-memory state, move to Redis before multi-instance deploy`
3. **Non-obvious invariant** on a public contract when types alone cannot express it (1–2 lines max).

---

## 5. Testing & Verification

- **Lazy code without its check is unfinished:** any new non-trivial logic (branch, loop, parser, financial math, auth/security, DB write, or bug fix) must ship with a focused test or assertion that fails when the logic breaks. Trivial edits need none.
- Run the project's full headless verification suite (build, typecheck, lint, format check, automated tests) before declaring work complete.
- End implementation replies with 1–2 concise lines stating: (a) what was skipped or not checked, and (b) any risk the user should know.

---

## 6. Code Review Order

When reviewing diffs, PRs, or modules, inspect connected callers and real data flow (not only the diff) in strict priority order:

1. **Correct** — wrong output, crash, boundary/rounding/timezone bugs, broken untouched callers.
2. **Safe** — injection, missing auth/ownership/allowlist checks, leaked secrets, data loss, missing transaction.
3. **Holds under load** — race conditions, N+1 queries, unbounded lists/queues, unshared state.
4. **Tested** — risky logic lacking a test that fails on regression.
5. **Fast** — material slowdowns (skip micro-optimizations unless hot path).
6. **Lean** — dead code, unused options, duplicate logic, YAGNI abstractions, unnecessary dependencies.

Report only verified concrete cases (with smallest fix, preferring deletion). A `shortcut:` comment is a deliberate decision unless current scale crosses its limit.
