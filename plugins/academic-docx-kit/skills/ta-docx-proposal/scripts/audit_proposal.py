#!/usr/bin/env python3
"""Automated Thesis/Proposal Markdown, IEEE Citation, Readability, and Asset Auditor.

Usage:
    python audit_proposal.py path/to/Proposal.md --pdf-dir path/to/pdfs --check-assets
"""

import argparse
import os
import re
import sys
from pathlib import Path

FORBIDDEN_OPENERS = (
    "Untuk ",
    "Sehingga ",
    "Sedangkan ",
    "Dan ",
    "Atau ",
    "Di ",
    "Karena ",
    "Agar ",
    "Dengan ",
    "Melalui ",
    "Meskipun ",
    "Adapun ",
)

TRANSITIONAL_FILLERS = (
    "Namun,",
    "Selain itu,",
    "Oleh karena itu,",
    "Dengan demikian,",
    "Selanjutnya,",
    "Kemudian,",
    "Padahal,",
    "Akan tetapi,",
)

PERSONAL_PRONOUNS_RE = re.compile(r"\b(saya|aku|kita|kami|anda|kamu|dia|mereka)\b", re.IGNORECASE)
BARE_URL_RE = re.compile(
    r"(https?://peraturan\.bpk\.go\.id/?$|https?://jdih\.kemenkeu\.go\.id/?$|/index\.php/JIT/?$)"
)


def strip_fenced_code(text: str) -> str:
    return re.sub(r"```[\s\S]*?```", "", text)


def split_chapters(body: str) -> list[tuple[str, str]]:
    matches = list(re.finditer(r"^#\s+(BAB\s+[IVX]+\b[^\n]*)", body, re.MULTILINE))
    chapters: list[tuple[str, str]] = []
    for idx, m in enumerate(matches):
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(body)
        label = re.match(r"BAB\s+[IVX]+", m.group(1)).group(0)
        chapters.append((label, body[start:end]))
    return chapters


def audit_citations(body: str, bib_sec: str, pdf_dir: Path | None) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    body_cites = [int(x) for x in re.findall(r"\[(\d+)\]", body)]
    first_seen: list[int] = []
    for c in body_cites:
        if c not in first_seen:
            first_seen.append(c)

    bib_lines = [ln.strip() for ln in bib_sec.splitlines() if ln.strip().startswith("- [")]
    bib_nums = [int(re.match(r"- \[(\d+)\]", ln).group(1)) for ln in bib_lines]
    expected = list(range(1, len(bib_lines) + 1))

    if first_seen != expected:
        errors.append(
            f"IEEE citation first-appearance order mismatch: got {first_seen}, expected 1..{len(bib_lines)}"
        )
    if bib_nums != expected:
        errors.append(
            f"Bibliography numbering mismatch: got {bib_nums}, expected 1..{len(bib_lines)}"
        )

    journals = [ln for ln in bib_lines if "doi:" in ln.lower()]
    regs = [ln for ln in bib_lines if any(k in ln for k in ("Peraturan ", "Undang-Undang ", "Pengumuman "))]
    docs = [ln for ln in bib_lines if ln not in journals and ln not in regs]
    total = len(bib_lines)
    j_pct = (len(journals) / total * 100.0) if total else 0.0

    print(
        f"[CITATIONS] total={total} | journals={len(journals)} ({j_pct:.1f}%) | "
        f"regs={len(regs)} | docs={len(docs)} | strict_order={first_seen == expected and bib_nums == expected}"
    )

    if j_pct < 50.0:
        errors.append(f"Journal ratio {j_pct:.1f}% is below mandatory 50.0% floor.")
    elif j_pct < 55.0:
        warnings.append(f"Journal ratio {j_pct:.1f}% is below safe target margin 55.0%.")

    for ln in bib_lines:
        if BARE_URL_RE.search(ln):
            errors.append(f"Bare homepage URL in bibliography (use deep link/DOI): {ln[:110]}")
    for ln in regs + docs:
        if "Accessed:" not in ln:
            errors.append(f"Missing 'Accessed:' date in web/regulation entry: {ln[:110]}")

    if pdf_dir and pdf_dir.exists():
        pdf_files = [p for p in pdf_dir.iterdir() if p.suffix.lower() == ".pdf"]
        print(f"[PDF BANK]  local_pdfs={len(pdf_files)} in '{pdf_dir}' vs cited_journals={len(journals)}")
        if len(pdf_files) < len(journals):
            warnings.append(
                f"Local PDF bank ({len(pdf_files)}) has fewer PDFs than cited journals ({len(journals)})."
            )

    return errors, warnings


def audit_chapters(chapters: list[tuple[str, str]]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    for label, ch_raw in chapters:
        ch = strip_fenced_code(ch_raw)
        paras = [p.strip() for p in ch.split("\n\n") if p.strip()]
        narr = [
            p
            for p in paras
            if not p.startswith("#")
            and not p.startswith("|")
            and not p.startswith("-")
            and not p.startswith(">")
            and not p.startswith("$$")
            and not re.match(r"^\d+\.", p)
            and not p.startswith("**")
            and not p.startswith("Tabel ")
            and not p.startswith("Gambar ")
            and not p.startswith("Rumus ")
            and not p.startswith("---")
            and len(p.split()) >= 40
        ]

        p_lens: list[int] = []
        s_lens: list[int] = []
        bad_open: list[str] = []
        bad_fill: list[str] = []

        for idx, p in enumerate(narr, 1):
            clean = re.sub(r"\[\d+\]", "", p)
            w_cnt = len(clean.split())
            p_lens.append(w_cnt)
            if w_cnt > 150:
                errors.append(f"{label} para #{idx} exceeds hard ceiling 150 words ({w_cnt}w).")
            elif w_cnt > 130:
                warnings.append(f"{label} para #{idx} exceeds target 130 words ({w_cnt}w).")

            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\*])", clean) if s.strip()]
            fill_cnt = 0
            for s in sents:
                sc = s.lstrip("*")
                sw = len(s.split())
                s_lens.append(sw)
                if sw > 40:
                    errors.append(f"{label} para #{idx} has sentence >40 words ({sw}w): {s[:70]}...")
                if any(sc.startswith(op) for op in FORBIDDEN_OPENERS):
                    bad_open.append(f"p{idx}: {s[:45]}")
                if any(sc.startswith(fl) for fl in TRANSITIONAL_FILLERS):
                    fill_cnt += 1
            if fill_cnt > 1:
                bad_fill.append(f"p{idx} ({fill_cnt} fillers)")

        # Also enforce hard 40-word sentence ceiling on list items (`- ` / `1. `)
        list_s40: list[str] = []
        for raw_ln in ch.splitlines():
            st = raw_ln.strip()
            lm = re.match(r"^(?:[-*]|\d+\.)\s+(.+)$", st)
            if not lm:
                continue
            item_clean = re.sub(r"\[\d+\]", "", lm.group(1))
            for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\*])", item_clean):
                s = s.strip()
                if not s:
                    continue
                sw = len(s.split())
                if sw > 40:
                    list_s40.append(f"({sw}w) {s[:65]}...")

        # Check non-KBBI typos, non-Arial floor/ceil glyphs, and citations in Table/Figure captions
        non_kbbi_handal = len(re.findall(r"\bhandal\b", ch, re.IGNORECASE))
        raw_math_glyphs = [g for g in ("⌊", "⌋", "⌈", "⌉") if g in ch]
        caption_cites = [
            ln.strip()[:80]
            for ln in ch.splitlines()
            if re.match(r"^(Tabel|Gambar)\s+\d+\.\d+\b", ln.strip()) and re.search(r"\[\d+\]", ln)
        ]

        parens = len(re.findall(r"\([^)]+\)", ch))
        dimana = len(re.findall(r"\bdi mana\b", ch, re.IGNORECASE))
        # Enforce zero personal pronouns across all narrative/lists; exempt standardized SUS self-report table cells
        ch_non_sus = "\n".join(
            ln
            for ln in ch.splitlines()
            if not re.match(r"^\|\s*\d+\s*\|\s*(?:Positif|Negatif)\s*\|", ln.strip())
        )
        prons = PERSONAL_PRONOUNS_RE.findall(ch_non_sus)
        bticks = ch.count("`")
        upright_etal = [
            ln.strip()[:80]
            for ln in ch.splitlines()
            if ln.strip().startswith("Sumber:") and re.search(r"(?<!\*)et al\.(?!\*)", ln)
        ]

        avg_p = (sum(p_lens) / len(p_lens)) if p_lens else 0.0
        avg_s = (sum(s_lens) / len(s_lens)) if s_lens else 0.0
        s35 = sum(1 for x in s_lens if x >= 35)
        s40 = sum(1 for x in s_lens if x > 40) + len(list_s40)
        p_range = f"{min(p_lens)}-{max(p_lens)}w" if p_lens else "0w"

        print(
            f"[{label:6s}]    narr_paras={len(narr)} ({p_range}, avg={avg_p:.1f}) | "
            f"sents_avg={avg_s:.1f} (>=35:{s35}, >40:{s40}) | parens={parens} | "
            f"openers={len(bad_open)} | fillers={len(bad_fill)} | dimana={dimana} | "
            f"prons={len(prons)} | backticks={bticks}"
        )

        if list_s40:
            errors.append(f"{label} list item sentence >40 words: {list_s40}")
        if non_kbbi_handal > 0:
            errors.append(f"{label} contains non-KBBI word 'handal' ({non_kbbi_handal} hit(s); use 'andal').")
        if raw_math_glyphs:
            errors.append(f"{label} contains raw non-Arial math glyph(s) {raw_math_glyphs}; use floor(...)/ceil(...).")
        if caption_cites:
            warnings.append(f"{label} caption contains citation marker (move to 'Sumber:' line): {caption_cites}")
        if avg_s > 24.0:
            errors.append(f"{label} average sentence length {avg_s:.1f} exceeds ceiling 24.0.")
        if label == "BAB I" and parens > 20:
            errors.append(f"BAB I parenthetical count {parens} exceeds ceiling 20.")
        if bad_open:
            errors.append(f"{label} forbidden sentence openers: {bad_open}")
        if bad_fill:
            errors.append(f"{label} excessive transitional fillers: {bad_fill}")
        if dimana > 0:
            errors.append(f"{label} contains non-standard 'di mana' ({dimana} hit(s)).")
        if prons:
            errors.append(f"{label} contains personal pronouns: {prons}")
        if bticks > 0:
            errors.append(f"{label} contains inline backticks ({bticks}).")
        if upright_etal:
            errors.append(f"{label} Sumber line has upright 'et al.' (must be '*et al.*'): {upright_etal}")

    # Cross-subsection 3-gram repetition warning (guards against 2.3 vs 2.6-2.12 duplication)
    full_body = "\n".join(c for _, c in chapters)
    sec_matches = list(re.finditer(r"^#{2,3}\s+(.+)$", full_body, re.MULTILINE))
    sec_ngrams: list[tuple[str, set[tuple[str, str, str]]]] = []
    for idx, m in enumerate(sec_matches):
        title = m.group(1).strip()
        start = m.end()
        end = sec_matches[idx + 1].start() if idx + 1 < len(sec_matches) else len(full_body)
        words = re.findall(r"[a-z0-9]+", full_body[start:end].lower())
        grams = {(words[j], words[j + 1], words[j + 2]) for j in range(max(0, len(words) - 2))}
        if len(grams) >= 40:
            sec_ngrams.append((title, grams))
    for i in range(len(sec_ngrams)):
        t1, g1 = sec_ngrams[i]
        for j in range(i + 1, len(sec_ngrams)):
            t2, g2 = sec_ngrams[j]
            overlap = len(g1 & g2) / min(len(g1), len(g2))
            if overlap >= 0.14:
                warnings.append(
                    f"High 3-gram overlap ({overlap * 100:.1f}%) between '{t1[:35]}' and '{t2[:35]}'."
                )

    return errors, warnings


def audit_assets_and_terms(
    proposal_text: str,
    proposal_path: Path,
    assets_base: Path | None = None,
    forbidden_terms: list[str] | None = None,
) -> list[str]:
    errors: list[str] = []
    base_dir = assets_base if assets_base else proposal_path.resolve().parent

    for img_m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", proposal_text):
        rel = img_m.group(1).strip()
        if re.match(r"^https?://", rel, re.IGNORECASE):
            continue
        candidate = (base_dir / rel).resolve()
        if not candidate.exists():
            errors.append(f"[Asset] Referenced image missing on disk: {rel} (resolved: {candidate})")

    for term in forbidden_terms or []:
        clean = term.strip()
        if clean and clean in proposal_text:
            errors.append(f"[Forbidden Term] Stale/disallowed term found in Markdown: {clean!r}")

    print(
        f"[ASSETS]    checked referenced images (base={base_dir}) "
        f"+ {len(forbidden_terms or [])} forbidden term(s) | errors={len(errors)}"
    )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Indonesian Thesis/Proposal Markdown, IEEE citations, and readability.")
    parser.add_argument("proposal", help="Path to Proposal/Thesis Markdown file")
    parser.add_argument("--pdf-dir", default="", help="Optional directory containing cited journal PDFs")
    parser.add_argument("--assets-dir", default="", help="Base directory for relative image paths (defaults to proposal parent dir)")
    parser.add_argument("--max-title-words", type=int, default=14, help="Maximum allowed title words (default: 14)")
    parser.add_argument("--forbidden-terms", default="", help="Comma-separated stale/pruned terms that must not appear in the draft")
    parser.add_argument("--check-assets", "--check-ssot", dest="check_assets", action="store_true", help="Verify referenced image files exist on disk")
    args = parser.parse_args()

    prop_path = Path(args.proposal)
    if not prop_path.exists():
        print(f"ERROR: File not found: {prop_path}", file=sys.stderr)
        return 1

    text = prop_path.read_text(encoding="utf-8")
    if "# DAFTAR PUSTAKA" not in text:
        print("ERROR: Missing '# DAFTAR PUSTAKA' section.", file=sys.stderr)
        return 1

    body, bib_sec = text.split("# DAFTAR PUSTAKA", 1)
    title_match = re.match(r"^#\s+(.+)$", body.strip(), re.MULTILINE)
    errors: list[str] = []
    warnings: list[str] = []

    if title_match:
        title_words = len(title_match.group(1).split())
        print(f"[TITLE]     words={title_words}/{args.max_title_words}")
        if args.max_title_words > 0 and title_words > args.max_title_words:
            errors.append(f"Title exceeds {args.max_title_words}-word limit ({title_words} words).")

    c_err, c_warn = audit_citations(body, bib_sec, Path(args.pdf_dir) if args.pdf_dir else None)
    errors.extend(c_err)
    warnings.extend(c_warn)

    chapters = split_chapters(body)
    ch_err, ch_warn = audit_chapters(chapters)
    errors.extend(ch_err)
    warnings.extend(ch_warn)

    forbidden_list = [t for t in args.forbidden_terms.split(",") if t.strip()] if args.forbidden_terms else []
    if args.check_assets or forbidden_list:
        assets_base = Path(args.assets_dir) if args.assets_dir else None
        errors.extend(audit_assets_and_terms(text, prop_path, assets_base, forbidden_list))

    if warnings:
        print("\nWARNINGS:")
        for w in warnings:
            print(f"  - {w}")

    if errors:
        print("\nFAILURES:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("\nAUDIT RESULT: PASS (0 errors)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
