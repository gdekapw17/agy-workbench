"""Read-only DOCX inspector for thesis drafts, styles, tables, comments, and Mendeley fields.

Safe to run on any DOCX with live Mendeley Cite citations (never modifies the file).
"""

from __future__ import annotations

import argparse
import re
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
W = f"{{{NS['w']}}}"
JUSTIFIED_STYLES = {"Normal", "TAList1", "ListParagraph"}
LEAKED_MD_STAR_RE = re.compile(r"\*\*|(?:^|[\s(\[\"'])\*[^\s*]|[^\s*]\*(?:$|[\s)\],.;:!?\"'])")
FAKE_BULLET_RE = re.compile(r"^[•▪◦‣]")


def _check_numbering_xml(z: zipfile.ZipFile) -> tuple[list[str], dict[str, str]]:
    """Validate OOXML element order in word/numbering.xml and map numId -> primary numFmt."""
    errors: list[str] = []
    num_fmt_map: dict[str, str] = {}
    if "word/numbering.xml" not in z.namelist():
        return errors, num_fmt_map

    root = ET.fromstring(z.read("word/numbering.xml"))
    seen_num = False
    abs_fmt: dict[str, str] = {}
    for child in root:
        tag = child.tag.split("}")[-1]
        if tag == "abstractNum":
            if seen_num:
                errors.append(
                    "word/numbering.xml schema violation: <w:abstractNum> appears after <w:num>."
                )
            aid = child.get(f"{W}abstractNumId", "")
            lvl0 = child.find("w:lvl[@w:ilvl='0']", NS)
            if lvl0 is None:
                lvl0 = child.find("w:lvl", NS)
            fmt_el = lvl0.find("w:numFmt", NS) if lvl0 is not None else None
            abs_fmt[aid] = fmt_el.get(f"{W}val", "") if fmt_el is not None else ""
        elif tag == "num":
            seen_num = True
            nid = child.get(f"{W}numId", "")
            aref = child.find("w:abstractNumId", NS)
            aid = aref.get(f"{W}val", "") if aref is not None else ""
            num_fmt_map[nid] = abs_fmt.get(aid, "")
    return errors, num_fmt_map


def _twips_to_cm(val: str | None) -> float | None:
    if not val or not val.lstrip("-").isdigit():
        return None
    return round(int(val) / 566.929, 2)


def read_docx(
    docx_path: Path,
    summary_only: bool = False,
    comments_only: bool = False,
    verify: bool = False,
) -> int:
    if not docx_path.exists():
        print(f"ERROR: File not found: {docx_path}")
        return 1

    with zipfile.ZipFile(docx_path, "r") as z:
        names = set(z.namelist())
        doc_root = ET.fromstring(z.read("word/document.xml"))
        body = doc_root.find("w:body", NS)

        # Sections & margins
        sections = doc_root.findall(".//w:sectPr", NS)
        section_info: list[dict] = []
        for i, sect in enumerate(sections, 1):
            pg_mar = sect.find("w:pgMar", NS)
            pg_num = sect.find("w:pgNumType", NS)
            margins = {}
            if pg_mar is not None:
                for side in ("top", "bottom", "left", "right"):
                    margins[side] = _twips_to_cm(pg_mar.get(f"{{{NS['w']}}}{side}"))
            fmt = pg_num.get(f"{{{NS['w']}}}fmt") if pg_num is not None else "decimal"
            section_info.append({"index": i, "margins_cm": margins, "num_fmt": fmt})

        # Validate numbering.xml schema order & map numIds
        numbering_errors, num_fmt_map = _check_numbering_xml(z)

        # Walk paragraphs & tables
        style_counts: Counter[str] = Counter()
        highlighted_citations: list[str] = []
        mendeley_field_count = 0
        table_count = 0
        drawing_count = 0
        seq_tabel_count = 0
        seq_gambar_count = 0
        tc_rumus_count = 0
        lines: list[str] = []
        quality_errors: list[str] = list(numbering_errors)
        sect_breaks_seen = 0

        for child in body:
            tag = child.tag.split("}")[-1]
            if tag == "tbl":
                table_count += 1
                rows = child.findall("w:tr", NS)
                # Scan table cells for live Mendeley/CSL citations and yellow placeholders
                for tag_el in child.findall(".//w:sdt/w:sdtPr/w:tag", NS):
                    tag_val = tag_el.get(f"{W}val", "")
                    if "MENDELEY_CITATION" in tag_val.upper():
                        mendeley_field_count += 1
                for cell_p in child.findall(".//w:p", NS):
                    cell_instrs = [el.text for el in cell_p.findall(".//w:instrText", NS) if el.text]
                    if any("CSL_CITATION" in x or "MENDELEY" in x.upper() for x in cell_instrs):
                        mendeley_field_count += 1
                    for run in cell_p.findall("w:r", NS):
                        rpr = run.find("w:rPr", NS)
                        if rpr is not None:
                            hl = rpr.find("w:highlight", NS)
                            if hl is not None and hl.get(f"{W}val") == "yellow":
                                rt = "".join(t.text for t in run.findall("w:t", NS) if t.text).strip()
                                if rt:
                                    highlighted_citations.append(rt)
                lines.append(f"\n[TABLE #{table_count} | {len(rows)} rows]")
                if not summary_only and not comments_only:
                    for r in rows:
                        cells = [
                            "".join(t.text for t in c.findall(".//w:t", NS) if t.text).strip()
                            for c in r.findall("w:tc", NS)
                        ]
                        lines.append("  | " + " | ".join(cells) + " |")
                continue

            if tag != "p":
                continue

            ppr = child.find("w:pPr", NS)
            style = "Normal"
            jc_val: str | None = None
            num_id_val: str | None = None
            if ppr is not None:
                ps = ppr.find("w:pStyle", NS)
                if ps is not None:
                    style = ps.get(f"{W}val") or "Normal"
                jc_el = ppr.find("w:jc", NS)
                if jc_el is not None:
                    jc_val = jc_el.get(f"{W}val")
                num_pr = ppr.find("w:numPr", NS)
                if num_pr is not None:
                    nid_el = num_pr.find("w:numId", NS)
                    if nid_el is not None:
                        num_id_val = nid_el.get(f"{W}val")

            in_body_section = sect_breaks_seen >= 2

            # Check Mendeley / CSL fields (both modern MENDELEY_CITATION_v3 SDTs and legacy instrText)
            for tag_el in child.findall(".//w:sdt/w:sdtPr/w:tag", NS):
                tag_val = tag_el.get(f"{W}val", "")
                if "MENDELEY_CITATION" in tag_val.upper():
                    mendeley_field_count += 1
            instrs = [el.text for el in child.findall(".//w:instrText", NS) if el.text]
            if any("CSL_CITATION" in x or "MENDELEY" in x.upper() for x in instrs):
                mendeley_field_count += 1

            # Check yellow-highlighted citation runs
            for run in child.findall("w:r", NS):
                rpr = run.find("w:rPr", NS)
                if rpr is not None:
                    hl = rpr.find("w:highlight", NS)
                    if hl is not None and hl.get(f"{W}val") == "yellow":
                        rt = "".join(t.text for t in run.findall("w:t", NS) if t.text).strip()
                        if rt:
                            highlighted_citations.append(rt)

            raw_text = "".join(t.text for t in child.findall(".//w:t", NS) if t.text)
            text = raw_text.strip()

            # Prevent empty headings anywhere (creates blank rows in Navigation Pane & TOC)
            if style in ("Heading1", "TAJudulBAB", "TASubbab", "TASubsubbab") and not text:
                quality_errors.append(
                    f"Empty heading paragraph detected ([{style}]) — creates blank Navigation Pane / TOC entry."
                )

            # Quality guardrails on Section 3 (main thesis body)
            if in_body_section and text:
                if LEAKED_MD_STAR_RE.search(text):
                    quality_errors.append(
                        f"Leaked Markdown asterisk in [{style}]: {text[:80]!r}"
                    )
                if "![" in text:
                    quality_errors.append(
                        f"Raw unrendered Markdown image syntax in [{style}]: {text[:80]!r}"
                    )
                if "_ganjil" in text or "_genap" in text:
                    quality_errors.append(
                        f"Raw unformatted subscript underscore in [{style}]: {text[:80]!r}"
                    )
                if FAKE_BULLET_RE.match(raw_text):
                    quality_errors.append(
                        f"Hardcoded text bullet instead of native Word <w:numPr> in [{style}]: {text[:70]!r}"
                    )
                if style == "ListParagraph":
                    if not num_id_val or num_fmt_map.get(num_id_val) != "bullet":
                        quality_errors.append(
                            f"ListParagraph missing native Word bullet numId (got {num_id_val!r}): {text[:70]!r}"
                        )
                soft_breaks = [
                    br
                    for br in child.findall(".//w:br", NS)
                    if br.get(f"{W}type") not in ("page", "column")
                ]
                is_justified = jc_val == "both" or (jc_val is None and style in JUSTIFIED_STYLES)
                if soft_breaks and is_justified:
                    quality_errors.append(
                        f"Soft line break (<w:br/>) inside justified [{style}] causes word stretching: {text[:70]!r}"
                    )

            has_drawing = child.find(".//w:drawing", NS) is not None
            if has_drawing:
                drawing_count += len(child.findall(".//w:drawing", NS))
            if any("SEQ Tabel" in x for x in instrs):
                seq_tabel_count += 1
            if any("SEQ Gambar" in x for x in instrs):
                seq_gambar_count += 1
            if any("TC " in x and "\\f R" in x for x in instrs):
                tc_rumus_count += 1
            if text or style in ("Heading1", "TAJudulBAB") or has_drawing:
                style_counts[style] += 1
                if has_drawing and not text:
                    lines.append(f"[{style}] <IMAGE/DRAWING>")
                elif text:
                    lines.append(f"[{style}] {text}")
                elif style == "Heading1":
                    lines.append("[Heading1] <AUTO-BAB>")

            if ppr is not None and ppr.find("w:sectPr", NS) is not None:
                sect_breaks_seen += 1

        # Read comments if present
        comments: list[tuple[str, str, str]] = []
        if "word/comments.xml" in names:
            c_root = ET.fromstring(z.read("word/comments.xml"))
            for c in c_root.findall("w:comment", NS):
                cid = c.get(f"{{{NS['w']}}}id", "")
                author = c.get(f"{{{NS['w']}}}author", "Unknown")
                ctext = "".join(t.text for t in c.findall(".//w:t", NS) if t.text).strip()
                comments.append((cid, author, ctext))

    # Print output
    print(f"=== DOCX REPORT: {docx_path.name} ===")
    print("Sections:")
    for s in section_info:
        print(f"  Section {s['index']}: margins_cm={s['margins_cm']} num_fmt={s['num_fmt']}")
    print("Style Counts:", dict(style_counts.most_common()))
    print(
        f"Tables: {table_count} | Drawings: {drawing_count} | "
        f"SEQ Captions (Tabel/Gambar): {seq_tabel_count}/{seq_gambar_count} | "
        f"Rumus TC Fields: {tc_rumus_count}"
    )
    print(f"Live Mendeley/CSL Citation Fields: {mendeley_field_count}")
    print(f"Yellow-Highlighted Placeholders ({len(highlighted_citations)}): {highlighted_citations}")
    print(f"Review Comments: {len(comments)}")

    if comments:
        print("\n=== COMMENTS ===")
        for cid, author, ctext in comments:
            print(f"  #{cid} ({author}): {ctext}")

    if not summary_only and not comments_only:
        print("\n=== DOCUMENT CONTENT ===")
        for ln in lines:
            print(ln)

    if verify:
        errors: list[str] = []
        if len(section_info) < 3:
            errors.append(f"Expected 3 sections (Cover, TOC, Body), got {len(section_info)}")
        else:
            s3 = section_info[-1]["margins_cm"]
            if s3 != {"top": 3.0, "bottom": 3.0, "left": 4.0, "right": 3.0}:
                errors.append(f"Section 3 margins mismatch: expected 4-3-3-3 cm, got {s3}")
        if style_counts.get("Heading1", 0) == 0:
            errors.append("No Heading1 (<AUTO-BAB>) paragraphs found.")
        if style_counts.get("TAJudulBAB", 0) == 0:
            errors.append("No TAJudulBAB paragraphs found.")
        if style_counts.get("TASubbab", 0) == 0:
            errors.append("No TASubbab paragraphs found.")
        errors.extend(quality_errors)
        if errors:
            print("\nVERIFY FAILED:")
            for e in errors:
                print(f"  - {e}")
            return 2
        print(
            "\nVERIFY PASSED: STIKOM Bali sections, 4-3-3-3 margins, TA styles, "
            "unified headings (zero empty headings), native bullets, zero leaked Markdown asterisks, "
            "and zero stretched list breaks intact."
        )

    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect a DOCX file read-only.")
    parser.add_argument("docx", type=Path, help="Path to .docx file")
    parser.add_argument("--summary", action="store_true", help="Show metadata, styles, and citation counts only")
    parser.add_argument("--comments", action="store_true", help="Show summary + Word review comments only")
    parser.add_argument("--verify", action="store_true", help="Verify STIKOM Bali template structure and margins")
    args = parser.parse_args()
    raise SystemExit(read_docx(args.docx, args.summary, args.comments, args.verify))


if __name__ == "__main__":
    main()
