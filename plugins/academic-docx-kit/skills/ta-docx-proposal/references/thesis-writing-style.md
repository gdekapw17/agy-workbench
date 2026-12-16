# Thesis & Proposal Writing Style Guide (Indonesian Academic Standard)

This guide defines the writing style rules for all chapters (**BAB I through BAB V**) when drafting or revising an undergraduate thesis (*Skripsi / Tugas Akhir*), Master's thesis, or research proposal. It preserves **full technical rigor and factual accuracy** while enforcing a **calm, readable Indonesian academic prose cadence**.

> **Mandatory Output Language:** All drafted thesis and proposal prose MUST be written in formal, natural Indonesian (*Bahasa Indonesia akademik*) following KBBI/EYD conventions.

---

## 1. Core Principles

1. **One Paragraph = One Main Idea:** Never pack 3–4 distinct topics into a single wall of text.
2. **Gradual Deductive Flow:** Start from broad context or field observations, ground claims with peer-reviewed literature, narrow down to the specific problem, then present the proposed solution at a high level.
3. **Rigorous Substance, Grounded Indonesian Diction:** Use formal yet natural Indonesian academic phrasing rather than *Product Requirements Document* (PRD) specifications or stiff literal English translations.
4. **Avoid Cross-Section Redundancy:** Do not copy-paste detailed technical specifications across *Latar Belakang*, *Rumusan Masalah*, *Tujuan Penelitian*, *Manfaat Penelitian*, *Ruang Lingkup Penelitian*, and *Sistematika Penulisan*.
5. **Conjunction Economy & Subject-First Sentences:**
   - **Never start a sentence with intra-sentence conjunctions or prepositions:** Forbidden sentence openers include `Untuk`, `Sehingga`, `Sedangkan`, `Dan`, `Atau`, `Di` (including `Di sisi lain`, `Di samping itu`), `Karena`, `Agar`, `Dengan`, `Melalui`, `Meskipun`, and `Adapun` when avoidable. Start sentences with a clear noun/subject instead.
   - **Eliminate unnecessary transitional filler connectors:** Do **not** chain consecutive sentences with reflexive connectors (`Namun`, `Selain itu`, `Oleh karena itu`, `Dengan demikian`, `Selanjutnya`, `Kemudian`, `Padahal`, `Akan tetapi`). Use at most **1 transitional connector per paragraph**, and only when a genuine logical contrast or causal pivot requires it.
   - **Avoid non-standard `"di mana"`** as a relative clause connector in formal Indonesian; restructure into active/passive clauses with `yang` or a clean noun phrase.
   - **Strict Objective Voice:** Never use personal pronouns (*saya, aku, kita, kami, anda, kamu, dia, mereka*). Use passive academic phrasing or `"Penulis"`.

### Citation, Verification & Anti-Hallucination Policy
- Use **IEEE style** via Mendeley (`[1]`, `[2]`, strictly ordered by first appearance across BAB I–IV; audit and renumber after every drafting phase).
- Sources should be **≤ 10 years old** (prioritize the most recent 5 years; active statutory regulations still in force are permitted when paired with recent scientific literature).
- Maintain **≥ 50% scientific publications** (target safe margin **≥ 55%** accredited journals/proceedings); the remainder may be textbooks, official government regulations, or official vendor/platform documentation. Unofficial blogs, personal Medium posts, StackOverflow, and Wikipedia are prohibited.
- Every online/web/documentation/regulation reference MUST include `Accessed: <Mon. DD, YYYY>.` and an active official **deep link** URL or DOI (never bare homepages).
- **6 Mandatory Prevention Gates (Anti-Hallucination & Zero-Drift):**
  1. ***Verify-Before-Write*:** Never rely on model memory for statutory articles, standards, thresholds, or tool status. Verify exact primary sources before writing.
  2. ***Check-PDF-Before-Cite*:** Before attaching `[n]` to any specific formula, threshold, article number, or factual claim, inspect the actual local source PDF to verify the claim, numbers, and page range verbatim (never guess by title or adopt flawed math from a cited paper).
  3. ***Single Computation Oracle*:** When a thesis includes worked numerical examples, formulas, or algorithm walkthroughs, generate and cross-check every worked example with a deterministic script (exact decimal math where relevant) rather than hand-calculating in prose.
  4. ***Boundary & Counter-Example Testing*:** Stress-test every mathematical formula or system scenario with boundary, edge, and counter-example cases.
  5. ***Automated Audit + Dry-Run DOCX Build + Independent Adversarial Review*:** Run `audit_proposal.py` and a dry-run `build_docx.py` (`--verify`) after every sub-phase, plus an independent review in a fresh chat window after each major milestone before final submission.
  6. ***Understand-First Comprehension Gate*:** After heavy conceptual/technical chapters, run a focused concept breakdown and examiner Q&A walkthrough with the author so the author personally masters every claim and formula they will defend.

---

## 2. Readability Budgets (Measurable Targets)

| Metric | Target Range | Hard Ceiling |
| :--- | :--- | :--- |
| **Narrative paragraph length** | **70 – 130 words** (4–7 concise sentences) | 150 words |
| **Average sentence length** | **16 – 22 words/sentence** | 24 words/sentence |
| **Long sentences (≥ 35 words)** | 0 – 3 sentences per chapter | No sentence > 40 words, and no single-sentence `(a), (b), (c)` specification walls |
| **Parenthetical frequency `( )`** | Max 1 per 2–3 sentences | For **BAB I**: ≤ 20 parentheticals total |

### Parenthetical & Abbreviation Rules
- Use parentheses **only** when introducing an official abbreviation for the first time or an essential foreign-term equivalent.
- After introducing an abbreviation once, use the short form consistently without repeating its full expansion.
- **Do not** insert multi-clause explanations or nested example lists inside parentheses mid-sentence; split them into separate sentences or move them to the proper chapter.

---

## 3. Chapter-Appropriate Technical Depth (Anti-Over-Specification)

| Chapter | What MUST Be Covered | What MUST Be Deferred to Other Chapters |
| :--- | :--- | :--- |
| **BAB I Pendahuluan** | Field problem urgency, gap in existing solutions, high-level proposed solution, concise 1-sentence *Rumusan Masalah* and *Tujuan Penelitian*, concrete *Manfaat*, macro *Ruang Lingkup*, and *Sistematika Penulisan*. | Detailed mathematical formulas, low-level operational mechanics, protocol specs, and long metric definitions. |
| **BAB II Tinjauan Pustaka** | *State of the Art* (comparison table + synthesis), comparative rationale for architecture/method choices, complete theoretical & regulatory foundations, and formal evaluation metric definitions/formulas. | Code-level implementation, operational test scripts, and empirical test results. |
| **BAB III Metode Penelitian** | Research scope/target subjects, tools & materials, data collection techniques, research stages (flowchart), system & operational design, dataset & ground-truth protocol, and testing/evaluation instrument tables. | Execution results discussion and final conclusions. |
| **BAB IV (Proposal)** | **Jadwal Kerja:** Timeline table plus concise descriptions of each research stage. | Never write *Hasil dan Pembahasan* or *BAB V Penutup* inside a **Proposal** document. |
| **BAB IV–V (Final Thesis)** | **BAB IV Hasil dan Pembahasan** (implementation + empirical results) and **BAB V Penutup** (conclusions directly answering each *Rumusan Masalah* + recommendations). | Do not repeat lengthy theoretical definitions already covered in BAB II. |

> **Sistematika Penulisan Consistency Rule:**
> - **Proposal:** BAB I PENDAHULUAN, BAB II TINJAUAN PUSTAKA, BAB III METODE PENELITIAN, BAB IV JADWAL KERJA, and DAFTAR PUSTAKA.
> - **Final Thesis Report:** BAB I–V (with BAB IV HASIL DAN PEMBAHASAN and BAB V PENUTUP).

---

## 4. Indonesian Academic Diction & Typography

1. **Introduce Technical Terms Gradually:** Introduce at most 1–2 new technical terms per paragraph, accompanied by natural Indonesian context.
2. **Avoid Non-KBBI & Stiff AI-Translated Phrasing:** Use KBBI standard spelling (e.g., *andal* instead of *handal*, *risiko* instead of *resiko*, *sistem* instead of *sistim*) and replace stiff PRD/buzzword phrasing with clear academic Indonesian.
3. **Italics vs. Upright Typography (in Indonesian Prose):**
   - **Italicize** non-standard foreign terms not yet assimilated into KBBI (e.g., *framework*, *dataset*, *ground truth*, *prompt*, *et al.*, *Black Box Testing*, *User Acceptance Testing*, *System Usability Scale*).
   - **Keep upright** proper product/platform/library names, file formats, official regulations, and acronyms (e.g., Android, Node.js, PostgreSQL, PDF, REST API, UAT, SUS, ISO 9241-11).
4. **Uniform Font in Narrative Prose (No Inline Backticks):**
   - **Never** use Markdown inline code backticks (`` `...` ``) inside thesis narrative paragraphs or list items, because `build_docx.py` renders backticks in `Consolas` monospace instead of uniform body font.
   - Reserve monospace font strictly for dedicated source-code listings in BAB IV or Appendices.
5. **1-to-1 Alignment Across Research Questions, Objectives, and Conclusions:**
   - *Rumusan Masalah* and *Tujuan Penelitian* MUST pair 1-to-1 as concise single sentences focused on *what is built, how it is applied, and how it is evaluated*.

---

## 5. Pre-Build Verification Checklist

Before running `build_docx.py`, confirm:
- [ ] Written entirely in formal, natural Indonesian with zero personal pronouns (*saya/kita/kami/anda/mereka*).
- [ ] Zero sentence-initial conjunctions/prepositions (`Untuk`, `Sehingga`, `Sedangkan`, `Dan`, `Atau`, `Di`, `Karena`, `Agar`, `Dengan`, `Melalui`, `Meskipun`) and zero excessive transitional fillers (`Namun`, `Selain itu`, `Oleh karena itu`, `Dengan demikian`, `Selanjutnya`, `Padahal`, `di mana`).
- [ ] Narrative paragraphs stay around 70–130 words; average sentence length 16–22 words; zero sentences > 40 words.
- [ ] Zero inline backticks (`` `...` ``) or raw non-Arial Unicode math glyphs inside narrative prose.
- [ ] Technical details respect chapter boundaries (no BAB II/III specs leaking into BAB I).
- [ ] *Sistematika Penulisan* matches the document type (Proposal vs Final Thesis).
- [ ] Every citation marker `[1]`–`[N]` maps 1-to-1 to `# DAFTAR PUSTAKA`, appears in strictly sequential IEEE order, maintains ≥ 55% scientific journals, includes `Accessed:` + official URL/DOI, and was verified against the source PDF.
- [ ] `audit_proposal.py` passes with 0 errors and `build_docx.py` passes `--verify`.
