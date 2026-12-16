---
name: ta-docx-proposal
description: >-
  Use this skill when reading, drafting, auditing, building, or verifying
  Indonesian Tugas Akhir / Proposal / Thesis DOCX files from Markdown drafts,
  generating Mendeley BibTeX & citation placement guides, injecting live
  Mendeley Cite v3 Content Controls, or inspecting advisor review comments in
  DOCX files without breaking live Mendeley fields.
---

# Academic Thesis & Proposal DOCX Workflow (`ta-docx-proposal`)

This reusable plugin skill connects Markdown proposal/thesis drafting to a clean Word template (default: ITB STIKOM Bali `resources/template-stikom.docx`, replaceable for any campus via `prepare_template.py`) while keeping live **Mendeley Cite** integration safe, automated, and verifiable.

> **Script Path Convention:** The helper scripts live inside this skill directory (`scripts/` relative to this `SKILL.md`, e.g., `~/.gemini/config/plugins/academic-docx-kit/skills/ta-docx-proposal/scripts/`). Replace `$SCRIPTS` below with that absolute path (or `.agents/skills/ta-docx-proposal/scripts` if mirrored inside a workspace).

## Mandatory Guardrails

1. **Live Mendeley Safety:** Once the user edits or inserts live Mendeley Cite citations directly into a `.docx` file, **never overwrite that file with `build_docx.py`**. Use `read_docx.py` (strictly read-only) to inspect text and advisor review comments.
2. **Mandatory Thesis Writing Style (All Chapters):** Before drafting or revising any chapter (`BAB I`–`BAB V`), **read and follow** [references/thesis-writing-style.md](./references/thesis-writing-style.md) (70–130 words/paragraph, 16–22 words/sentence, minimal parentheticals, strict conjunction economy without sentence-initial connectors, chapter-appropriate technical depth, natural Indonesian academic diction, and Proposal vs Final Thesis *Sistematika* alignment).
3. **Python Prerequisites:** Requires Python 3.10+ with `python-docx` (`pip install python-docx`).

---

## 1. Build Formatted DOCX + Mendeley Helpers from Markdown

Run [build_docx.py](./scripts/build_docx.py):

```powershell
# Standard build (yellow citation placeholders for manual Mendeley Cite placement)
python "$SCRIPTS\build_docx.py" path/to/Proposal.md -o path/to/output/Proposal.docx

# Bulk live Mendeley Cite injection (using a seed DOCX exported/saved with references from Mendeley Library)
python "$SCRIPTS\build_docx.py" path/to/Proposal.md -o path/to/output/Proposal.docx --mendeley-seed path/to/mendeley-seed.docx

# Custom campus template override
python "$SCRIPTS\build_docx.py" path/to/Proposal.md -o path/to/output/Proposal.docx --template path/to/custom-template.docx
```

What this produces:
- `<output>.docx` — formatted with campus styles (`Normal` Arial 11pt 1.5 spacing 1.25 cm first-line indent, unified `Heading 1` with `Shift+Enter` so `BAB I PENDAHULUAN` stays a single heading in Navigation Pane & TOC, auto-numbered `TASubbab`/`TASubsubbab`, restarted `TAList1`, native Word Symbol bullets, Section 1 Cover with logo, Section 2 Roman-numbered auto-TOC, Section 3 Arabic-numbered 4-3-3-3 cm margins). With `--mendeley-seed`, all `[1]`–`[N]` become genuine live `MENDELEY_CITATION_v3` Content Controls (`<w:sdt>`) synced into `word/webextensions/webextension1.xml`; without `--mendeley-seed`, they are highlighted yellow for manual replacement.
- `<output_dir>/references.bib` — BibTeX file parsed from `# DAFTAR PUSTAKA` for 1-click drag-and-drop import into Mendeley Reference Manager.
- `<output_dir>/panduan-mendeley.md` — ordered placement guide mapping every `[n]` marker to its exact subbab, `Ctrl+F` sentence snippet, and journal title/DOI.

Pass `--no-highlight` only when generating a clean preview without Mendeley placeholders.

### Formatting Invariants & Automatic Quality Gate
`build_docx.py` automatically runs `read_docx.py --summary --verify` after saving every `.docx` and aborts if any formatting regression occurs:
- **Unified BAB Heading & Zero Empty Headings:** `# BAB I PENDAHULUAN` emits a single `Heading 1` paragraph with a `<w:br/>` break between `BAB I` and `PENDAHULUAN` + `space_after = 18pt` (never split across two headings and never followed by an empty spacer).
- **Nested Inline Formatting:** Recursive parser supporting `**bold with *italic* inside**`, `*italic with **bold** inside*`, `***bold+italic***`, inline code, and `[n]` citations — **zero raw `*` asterisks** leak into output.
- **No Stretched Justified List Lines:** Multi-line ordered list items emit a separate `Normal` paragraph aligned to `1.25 cm` instead of a soft `<w:br/>` break.
- **Native Word Bullets:** Attaches genuine Word OOXML `<w:numPr>` bullet definitions rather than hardcoded `"•\t"` text.
- **Mendeley WebExtension Sync:** Syncs `MENDELEY_CITATIONS` in `word/webextensions/webextension1.xml`, clearing stale references inherited from the template.

### Markdown Conventions Expected by `build_docx.py`
- Top cover block (before `# BAB I`): `# JUDUL PROPOSAL`, `**NAMA MAHASISWA (NIM)**`, and `**2026**`.
- Chapter heading: `# BAB I PENDAHULUAN`.
- Sub-headings: `## 1.1 Latar Belakang` (`TASubbab`, numeric prefix stripped automatically) and `### 2.3.1 ...` (`TASubsubbab`).
- Citations in prose: `[1]`, `[2]`, `[6]`, etc.
- Bibliography section: `# DAFTAR PUSTAKA` followed by `- [1] Author, “Title,” *Journal*, vol. ..., year, doi: ...`.

---

## 2. Audit Thesis Markdown, Readability & IEEE Citations

Run [audit_proposal.py](./scripts/audit_proposal.py) after every drafting sub-phase and before running `build_docx.py`:

```powershell
# Audit readability budgets, strict IEEE order, >=55% journal ratio, PDF count, and referenced image assets
python "$SCRIPTS\audit_proposal.py" path/to/Proposal.md --pdf-dir path/to/sitasi-pdf --check-assets

# Customize title word ceiling (default 14 words) or check forbidden/stale project terms
python "$SCRIPTS\audit_proposal.py" path/to/Proposal.md --max-title-words 15 --forbidden-terms "DraftLama,FiturDihapus"
```

---

## 3. Read & Verify DOCX (Safe for Live Mendeley Files)

Run [read_docx.py](./scripts/read_docx.py):

```powershell
# Verify template structure, 4-3-3-3 margins, and styles
python "$SCRIPTS\read_docx.py" path/to/output/Proposal.docx --summary --verify

# Read advisor Word comments and live Mendeley field count
python "$SCRIPTS\read_docx.py" path/to/Draft-Revisi-Dosen.docx --comments
```

---

## 4. Prepare or Refresh Clean Campus Template

Run [prepare_template.py](./scripts/prepare_template.py) to adapt this workflow to a new campus or updated reference DOCX:

```powershell
python "$SCRIPTS\prepare_template.py" "path/to/Reference-Campus-Proposal.docx" -o "path/to/custom-template.docx"
```

This strips Section 3 body content while preserving Section 1 (Cover + Logo), Section 2 (TOC/Daftar Tabel/Gambar/Rumus), Section 3 page setup (margins/orientation), custom Word styles, and Mendeley webextension metadata.
