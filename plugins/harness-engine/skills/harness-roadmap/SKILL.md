---
name: harness-roadmap
description: >-
  Plan and execute large multi-step tasks (backend modules, mobile modules,
  academic proposals/theses, or cross-module refactors) using a Roadmap/TODO-first
  strategy with automatic SSOT/harness synchronization, mandatory end-of-session
  handoff prompts, and a Post-Completion Quality Gate offering Sliced Module Audit
  and Guided HITL real-world testing.
---

# Roadmap-First Execution & Post-Completion Quality Gate (`harness-roadmap`)

Use this skill whenever a task spans a full module, multi-chapter document (e.g., thesis/proposal), or multi-window implementation track (e.g., Backend module, Mobile module, fullstack feature track).

> **Communication Standard:** Keep every plan, status update, audit finding, and testing instruction **beginner-friendly, clear, and concrete** — explain technical terms briefly when first introduced, state *what* is happening and *why*, and never sacrifice technical accuracy or completeness.

---

## 1. Dual-Mode Storage (Harness vs. Standalone)

Detect automatically whether `.harness/STATUS.md` exists in the workspace:

| Mode | Roadmap File Location | SSOT Sync Targets |
| :--- | :--- | :--- |
| **Harness Mode** (`.harness/STATUS.md` exists) | `.harness/docs/TODO-<TRACK>.md` (e.g., `TODO-BACKEND.md`, `TODO-MOBILE.md`, `TODO-PROPOSAL.md`) | `TODO-<TRACK>.md`, `.harness/STATUS.md`, affected `.harness/PROJECT_CONTEXT.md` & `.harness/skills/**` contracts, persona sync via `guard.mjs` |
| **Standalone Mode** (no `.harness/`) | `docs/TODO-<TRACK>.md` (or active working folder) | `TODO-<TRACK>.md` and any project README/spec files in scope |

---

## 2. Phase 0: Plan Roadmap / TODO-First (Mandatory Before Coding or Drafting)

Before executing any Step of a large task:

1. **Ground against reality:** Inspect existing files, schemas, routes, or drafts first.
2. **Create or update `TODO-<TRACK>.md`** breaking the entire track into ordered **Steps (`1..N`)** and **Sub-steps (`1.1, 1.2, ...`)**, where each Step maps cleanly to **1 Chat Window** (`<= ~10–12` files or 1 cohesive deliverable):
   - Status checkboxes: `[ ]` Pending, `[/]` In Progress, `[x]` Done
   - Concrete scope & target file paths / deliverables
   - Clear Verification / Exit Criteria per Step
   - Dedicated **`Post-Completion Quality Gates`** section at the bottom of the roadmap:
     - `[ ] Additional Stage 1: Full-Module Sliced Audit`
     - `[ ] Additional Stage 2: Guided HITL Real-World Testing`
3. **Auto-Refine Gate:** Present the roadmap overview clearly to the user (what each Step produces, how many windows are expected, and key risks) and **wait for `ok` / `lanjut`** before starting Step 1.

---

## 3. Phases 1..N: Step-by-Step Execution & Automatic SSOT Sync

Execute **only the active Step** (with all its Sub-steps) per chat window. Stop early and checkpoint if context nears `~70%`.

When a Step (or Sub-step batch) passes verification, **automatically synchronize all relevant SSOT files before closing the turn**:

1. **Roadmap (`TODO-<TRACK>.md`):** Mark completed Sub-steps and Step as `[x]` and record a concise verification note (commands/tests run and pass count).
2. **Living Status (`.harness/STATUS.md` in Harness Mode):**
   - Update active track/checkpoint row within the Rolling Window `K=3` budget (`<= 110` lines, `<= 14 KB`); archive older rows to `.harness/_archive/CHECKPOINTS_ARCHIVE.md`.
   - Reset `current_persona` to `Architect / Planner (architect)` upon closing the window.
3. **Domain & Contract SSOTs:** Update any affected living specs (e.g., `.harness/PROJECT_CONTEXT.md`, `.harness/skills/dev/api-contracts.md`, schema notes, or workspace guardrail skills) whenever contracts, routes, models, or conventions change.
4. **Git Handoff Block (when code changed):** Output a clean, explicit copy-ready Conventional Commits block (never run `git commit` / `git push` autonomously).

---

## 4. Mandatory End-of-Session Handoff Prompt (Steps 1 to N-1)

At the end of **every** session that still has remaining Steps or Sub-steps, always include a copy-ready Handoff Prompt Block so the user can open a **New Chat** and paste directly:

```markdown
### Handoff ke Tahap Berikutnya (<Step N+1 / Sub-step>)
- **Tahap Selesai:** `<Step N>` (`<ringkasan 1 baris hasil & status SSOT/TODO>`)
- **Sinkronisasi SSOT:** `TODO-<TRACK>.md`, `.harness/STATUS.md`, `<file SSOT lain jika ada>`
- **Target Berikutnya:** `<Step N+1 — tujuan & sub-step utama>`
- **Buka Chat Baru & Tempel Prompt Ini:**
> `Lanjutkan <TRACK> ke <Step N+1> sesuai .harness/STATUS.md dan <path/to/TODO-TRACK.md>. Kerjakan seluruh sub-step, verifikasi, sinkronkan SSOT, dan siapkan handoff tahap berikutnya.`
```

---

## 5. Post-Completion Quality Gate (When Final Step N Reaches 100%)

When **every planned Step (`1..N`)** of a module or track is complete, **do not silently end the track**. Always present:

1. **Module Completion Summary:** Clear recap of all completed Steps, verified checks, and synced SSOT files.
2. **Offer 2 Additional Quality Stages for the Completed Module** (let the user choose):
   - **Opsi 1 — Tahap Audit Menyeluruh (Sliced Read-Only Audit):** Audit menyeluruh yang dipecah per bagian (*slice*) agar 100% modul terperiksa tanpa celah (*anti-confirmation-bias*).
   - **Opsi 2 — Tahap Testing HITL (Panduan Pengujian Nyata Step-by-Step):** Panduan interaktif langkah demi langkah untuk membantu Anda menguji modul secara nyata di perangkat/lingkungan asli.
   - **Opsi 3 (Rekomendasi) — Keduanya Berurutan:** Jalankan **Audit Menyeluruh** dulu (perbaiki temuan penting jika ada), lalu tutup dengan **Testing HITL** secara nyata.
   - **Opsi 4 — Lewati & Lanjut Modul Berikutnya.**
3. **Copy-Ready Handoff Prompts for New Chat:** Provide ready-to-paste prompts for **Audit**, **HITL Testing**, and **Keduanya (mulai dari Audit)** so the user can immediately open a fresh chat for independent review or testing.

---

## 6. Additional Stage 1: Full-Module Sliced Audit (Read-Only)

Purpose: Catch logic bugs, security gaps, missing edge cases, contract drift, or document inconsistencies across **100% of the completed module** without author confirmation bias.

1. **Isolate Review Context:** Prefer a fresh chat (with `reviewer` persona in Harness Mode, or `harness-module-audit` when present) so source code is not edited during audit.
2. **Partition the Entire Module into Ordered Audit Slices (`A1..AK`):**
   - Never audit a whole large module in one rushed pass. Break it into logical parts so every file/chapter is explicitly assigned to a slice:
     - *Backend example:* `A1` Auth/Security & Tenant Isolation -> `A2` Core Domain & Calculations -> `A3` CRUD/DTOs/Validation -> `A4` Jobs/Integrations/Storage & Error Handling.
     - *Mobile/Web example:* `A1` Auth, ApiClient & Session Lifecycle -> `A2` Navigation, Layout & Design System -> `A3` Core Feature Screens & State -> `A4` Edge Cases, Offline/Error States & Accessibility.
     - *Proposal/Thesis example:* `A1` Sistematika & Keselarasan Rumusan Masalah-Tujuan-Metodologi -> `A2` Kedalaman Teknis & Konsistensi Data/Angka -> `A3` Readability, Paragraf & Gaya Bahasa Akademik -> `A4` Sitasi IEEE, Daftar Pustaka & Rasio Jurnal.
3. **Audit Priority Order:** Evaluate each slice strictly as **Correct -> Safe -> Holds under load -> Tested -> Fast -> Lean** (or academic rubric for proposals). Verify findings empirically; discard false positives.
4. **Deliverables & Slice Continuity:**
   - Maintain a **Module Audit Coverage Tracker** (e.g., `.harness/reports/<MODULE>-AUDIT/MODULE-AUDIT.md`) showing which slices are `[x]` Audited vs `[ ]` Pending and severity counts (`BLOCKER` / `MAJOR` / `MINOR`).
   - Execute **1 slice per chat** (or group tiny slices only if total files `<= 15`), explain findings in clear beginner-friendly language (*apa masalahnya, dampaknya ke pengguna, dan cara memperbaikinya*), sync `STATUS.md` & `TODO-<TRACK>.md`, and emit a **Handoff Prompt** to the next Audit Slice (`A2..AK`).
   - Once **100% of slices** are complete:
     - If `BLOCKER`/`MAJOR` findings exist, propose a focused Consolidation Patch Roadmap before HITL Testing.
     - Once clean (or patched), mark `Additional Stage 1` `[x]` in `TODO-<TRACK>.md` and offer the Handoff Prompt to **Additional Stage 2 (Guided HITL Testing)**.

---

## 7. Additional Stage 2: Guided HITL Real-World Testing

Purpose: Guide the user **step-by-step in real life** to verify that the finished module genuinely works end-to-end on their actual environment (browser, Android device/emulator, API client, WhatsApp, or Microsoft Word + Mendeley).

1. **Build a Concrete Test Plan (`TC-01..TC-M`):**
   - Cover: environment startup, main happy paths, validation & error handling, edge cases, and persistence/reload checks.
   - Present the checklist overview first so the user knows how many tests there are and what tools they need.
2. **Interactive Step-by-Step Guidance (Never Dump Everything Unchecked):**
   - Guide **1 test case (or 1 small related batch of 2–3 quick checks) at a time**.
   - For each test case, always provide:
     1. **Tujuan Uji (Singkat):** Apa yang sedang dibuktikan dan kenapa ini penting.
     2. **Persiapan / Perintah:** Perintah copy-ready (mis. menjalankan server, seed akun demo, atau membuka file tertentu) jika dibutuhkan.
     3. **Langkah Nyata User:** Instruksi klik/ketik/aksi bernomor yang sangat jelas dan ramah pemula.
     4. **Hasil yang Diharapkan (Expected Result):** Tanda konkret bahwa pengujian berhasil (teks di layar, status HTTP, pesan error yang benar, tampilan PDF/DOCX).
     5. **Check-in:** Minta user membalas **`PASS`** untuk lanjut ke `TC` berikutnya, atau **`FAIL`** beserta pesan error/gejala/screenshot agar agen langsung membantu memperbaiki.
3. **Handle Failures Immediately & Transparently:**
   - If a test reports `FAIL`, explain the root cause clearly in plain language, fix it cleanly (switching to `coder` in Harness Mode and re-running automated checks), then ask the user to re-test that exact `TC` until `PASS`.
4. **Close & Certify:**
   - When all `TC-01..TC-M` pass, record the HITL Test Summary in `TODO-<TRACK>.md` (mark `Additional Stage 2` `[x]`) and `.harness/STATUS.md`, provide any final Git Handoff Block, and emit a **Handoff Prompt** for the next module or track.
