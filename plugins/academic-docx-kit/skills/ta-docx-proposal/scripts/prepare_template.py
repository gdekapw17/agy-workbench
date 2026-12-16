"""Prepare a clean ITB STIKOM Bali DOCX template from an existing reference proposal.

Preserves:
- Section 1 (Cover page, layout, STIKOM logo drawing)
- Section 2 (DAFTAR ISI, DAFTAR TABEL, DAFTAR GAMBAR, DAFTAR RUMUS + auto-TOC fields, Roman numerals)
- Section 3 page setup (A4, margins 4-3-3-3 cm, Arabic numerals, headers/footers)
- All custom styles (Normal, Heading1, TABAB, TAJudulBAB, TASubbab, TASubsubbab, TAList1, Caption, etc.)
- Numbering definitions and embedded Mendeley Cite webextension

Removes:
- All body paragraphs and tables belonging to the reference proposal inside Section 3.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def enable_update_fields_on_open(doc: Document) -> None:
    """Instruct Word to prompt/update TOC and fields automatically on open."""
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        el = OxmlElement("w:updateFields")
        el.set(qn("w:val"), "true")
        settings.append(el)


def prepare_template(source_path: Path, output_path: Path) -> None:
    if not source_path.exists():
        raise FileNotFoundError(f"Source DOCX not found: {source_path}")

    doc = Document(str(source_path))
    body = doc.element.body

    # Locate the Section 2 -> Section 3 break (the 2nd paragraph-level w:sectPr inside w:body)
    sect_break_indices: list[int] = []
    children = list(body)
    for idx, child in enumerate(children):
        if child.tag == qn("w:p"):
            ppr = child.find(qn("w:pPr"))
            if ppr is not None and ppr.find(qn("w:sectPr")) is not None:
                sect_break_indices.append(idx)

    if len(sect_break_indices) < 2:
        raise RuntimeError(
            f"Expected at least 2 section break paragraphs (Cover->TOC, TOC->Body), found {len(sect_break_indices)}"
        )

    body_start_idx = sect_break_indices[1] + 1

    # Remove all body content after Section 2 break, EXCEPT the trailing body-level w:sectPr
    removed_count = 0
    for child in list(body)[body_start_idx:]:
        if child.tag == qn("w:sectPr"):
            continue
        body.remove(child)
        removed_count += 1

    # Sanitize cover text placeholders while preserving run formatting and logo drawing
    for idx, p in enumerate(doc.paragraphs[:20]):
        txt = p.text.strip()
        if idx == 0 and txt:
            _replace_paragraph_text_preserve_first_run(p, "JUDUL PROPOSAL TUGAS AKHIR")
        elif "(" in txt and ")" in txt and idx in (11, 12, 13):
            _replace_paragraph_text_preserve_first_run(p, "NAMA MAHASISWA (NIM)")

    enable_update_fields_on_open(doc)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    print(f"Prepared clean template: {output_path}")
    print(f"  Removed {removed_count} reference body elements from Section 3.")
    print(f"  Preserved {len(doc.sections)} sections and all custom STIKOM styles.")


def _replace_paragraph_text_preserve_first_run(paragraph, new_text: str) -> None:
    if not paragraph.runs:
        paragraph.text = new_text
        return
    paragraph.runs[0].text = new_text
    for run in paragraph.runs[1:]:
        run.text = ""


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare clean STIKOM Bali DOCX template.")
    parser.add_argument("source", type=Path, help="Reference DOCX (e.g., ta/PROPOSAL - DRAFT 4.docx)")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "resources" / "template-stikom.docx",
        help="Destination clean template path",
    )
    args = parser.parse_args()
    prepare_template(args.source, args.output)


if __name__ == "__main__":
    main()
