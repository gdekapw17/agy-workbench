# Universal Engineering Standards & Clean Git Handoff

## 1. Auto-Activate Engineering & Roadmap Skills

- Whenever designing, planning, implementing, refactoring, debugging, or reviewing application code, schema, API, worker, UI, or tests, read and apply the `senior-dev-minimalism` skill first (layered with any workspace-specific guardrail skill under `.agents/skills/`).
- Whenever designing, prototyping, implementing, or reviewing any user interface (web or mobile), also read and apply the `ui-craft-apple` skill (Apple Fluid Interface Design + Anti-AI-Slop UI standards, layered with any project-specific design system).
- For large multi-step initiatives (full backend/mobile modules, proposals/theses, or cross-module tracks), apply the `harness-roadmap` skill when available: plan a living `TODO-<TRACK>.md` first, sync progress automatically, emit a copy-ready Handoff Prompt at each session end, and offer **Sliced Module Audit** and/or **Guided HITL Testing** once all steps finish.

---

## 2. Communication Style (Beginner-Friendly & Technically Clear)

For every explanation, plan, error diagnosis, review finding, or step-by-step guide delivered to the user:

1. **Approachable & Clear:** Use friendly, beginner-accessible language while preserving full technical accuracy and clarity — never hide critical technical details, and never talk down to the user.
2. **Briefly Clarify Jargon:** When introducing a technical term, acronym, or architectural concept that may be unfamiliar, add a concise plain-language clarification in parentheses or one short sentence.
3. **Structured Actionability:** Organize explanations cleanly into **what happened / what is planned**, **why it matters**, and **clear next steps** with concrete examples or copy-ready commands.
4. **Concise by Default:** Keep responses focused and scannable with bullet points, short paragraphs, or numbered steps rather than dense walls of text.

---

## 3. Git Handoff Blocks & Clean Commit Message Standard

Whenever presenting copy-ready **Git Handoff Blocks** (`git add` / `git commit` / `git push`), enforce these rules strictly:

1. **Public-Facing & Self-Contained:** Write commit messages so any external reader or maintainer understands *what* changed and *why* purely from git history, without knowing internal planning docs.
2. **Zero Internal References (Subject, Body, and Footer):**
   - **Never** include internal roadmap, stage, phase, or window codes (e.g., `B1`, `M1`, `Window B1`, `Stage 1`, `Phase 2`, `Step 3`, `Sprint 1`).
   - **Never** include internal harness, ticket, checkpoint, or decision IDs or internal file paths (e.g., `CHK-...`, `DEC-035`, `.harness/`, `STATUS.md`, `TODO-*.md`).
   - **Never** mention agent personas or internal workflows (e.g., `architect`, `coder`, `verifier`, `Auto-Refine`, `harness`).
3. **Clean Conventional Commits Format:**
   - Use `<type>(<scope>): <imperative lowercase summary>` and keep the subject line concise (`<= 72` chars).
   - Focus the subject on the core capability or fix rather than cramming a comma-separated checklist into one subject line.
   - Use an optional `-m "<body...>"` (or split into separate atomic commits when concerns are independent) when extra technical context is useful.
4. **Explicit Staging & Secret Hygiene:**
   - Always stage files explicitly — never use `git add .` or `git add -A`.
   - Never stage secrets, credentials, local-only tooling, or build caches (`.env`, `.harness/`, `.agents/`, `*.pem`, `*.key`, auth state directories).
   - Refer to the `atomic-commit` skill for the full Conventional Commits type taxonomy and examples.
