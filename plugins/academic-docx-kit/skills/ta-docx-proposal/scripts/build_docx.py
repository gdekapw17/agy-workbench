"""Build a formatted ITB STIKOM Bali proposal DOCX from Markdown + generate Mendeley helpers.

Features:
- Uses resources/template-stikom.docx (preserves Cover, STIKOM logo, Roman-numbered TOC/Lists,
  Arabic-numbered Body with 4-3-3-3 cm margins, custom STIKOM styles, and Mendeley add-in).
- Maps Markdown structure to native STIKOM Word styles:
  * Cover title / Author (NIM) / Year -> Cover page paragraphs (logo untouched)
  * `# BAB I PENDAHULUAN` -> `Heading1` (auto `BAB I`) + `TAJudulBAB` (`PENDAHULUAN`) + spacer
  * `# DAFTAR PUSTAKA` -> page break + `TAJudulBAB` + Mendeley Insert Bibliography placeholder
  * `## 1.1 Subbab` -> `TASubbab` (strips leading `1.1 ` so Word auto-numbers & updates TOC)
  * `### 2.3.1 Subsubbab` -> `TASubsubbab` (strips leading `2.3.1 `)
  * Ordered lists (`1. ...`) -> `TAList1` with automatic restart-at-1 per list block
  * Nested bullets (`   - ...`) -> indented `ListParagraph` with bullet prefix
  * Markdown tables (`| ... |`) -> bordered Arial 10pt Word tables with shaded repeating headers
  * Inline `***bold italic***`, `**bold**`, `*italic*`, `` `code` ``
  * Citation markers `[1]`, `[2]`, `[6]–[8]` highlighted yellow for fast Mendeley Cite replacement
- Generates:
  * `references.bib` (BibTeX ready for 1-click drag-and-drop into Mendeley Reference Manager)
  * `panduan-mendeley.md` (ordered placement guide mapping every `[n]` to sentence context + reference)
"""

from __future__ import annotations

import argparse
import base64
import copy
import json
import random
import re
import uuid
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

DEFAULT_TEMPLATE = Path(__file__).resolve().parent.parent / "resources" / "template-stikom.docx"

CITATION_RE = re.compile(r"\[\d+(?:\s*[-–,]\s*\d+)*\]")
BAB_RE = re.compile(r"^#\s+BAB\s+[IVXLC0-9]+\s+(.+)$", re.IGNORECASE)
SUBBAB_RE = re.compile(r"^##\s+(?:\d+\.\d+\s+)?(.+)$")
SUBSUBBAB_RE = re.compile(r"^###\s+(?:\d+\.\d+\.\d+\s+)?(.+)$")
ORDERED_RE = re.compile(r"^(\d+)\.\s+(.+)$")
NESTED_BULLET_RE = re.compile(r"^(\s{2,})[-*]\s+(.+)$")
TOP_BULLET_RE = re.compile(r"^[-*]\s+(.+)$")
CONT_INDENT_RE = re.compile(r"^(\s{2,})(\S.*)$")
REF_LINE_RE = re.compile(r"^[-*]?\s*\[(\d+)\]\s+(.+)$")
AUTHOR_NIM_RE = re.compile(r"^\*{0,2}([A-Z][A-Za-z.\s]+?\(\d{6,}\))\*{0,2}$")
YEAR_RE = re.compile(r"^\*{0,2}(20\d{2})\*{0,2}$")


@dataclass
class ReferenceEntry:
    num: int
    raw: str
    authors: str
    title: str
    venue: str
    volume: str
    number: str
    pages: str
    month: str
    year: str
    doi: str
    url: str


@dataclass
class CitationOccurrence:
    marker: str
    nums: list[int]
    section: str
    snippet: str


def _normalize_text_tokens(text: str) -> set[str]:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return {t for t in cleaned.split() if len(t) > 1}


def _normalize_doi(doi: str) -> str:
    d = doi.strip().lower()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d)
    return d.rstrip(".")


class MendeleySeedLibrary:
    """Extracts live Mendeley Cite v3 UUID/itemData entries from a user-created seed DOCX."""

    def __init__(self, seed_docx: Path):
        if not seed_docx.exists():
            raise FileNotFoundError(f"Mendeley seed DOCX not found: {seed_docx}")
        self.seed_docx = seed_docx
        self.items_by_id: dict[str, dict] = {}
        self.ref_map: dict[int, dict] = {}
        self.injected_webext_entries: list[dict] = []
        self._first_seen_order: dict[int, int] = {}
        self._used_sdt_ids: set[int] = set()
        self._load_seed()

    def _load_seed(self) -> None:
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        w_val = f"{{{ns['w']}}}val"
        with zipfile.ZipFile(self.seed_docx, "r") as z:
            doc_root = ET.fromstring(z.read("word/document.xml"))
            for tag_el in doc_root.findall(".//w:sdt/w:sdtPr/w:tag", ns):
                val = tag_el.get(w_val, "")
                if val.startswith("MENDELEY_CITATION_v3_"):
                    payload = json.loads(
                        base64.b64decode(val.split("MENDELEY_CITATION_v3_", 1)[1]).decode("utf-8")
                    )
                    for item in payload.get("citationItems", []):
                        item_id = item.get("id")
                        if item_id and item_id not in self.items_by_id:
                            self.items_by_id[item_id] = item

            # Fallback: also read webextension1.xml MENDELEY_CITATIONS if present
            if not self.items_by_id and "word/webextensions/webextension1.xml" in z.namelist():
                we_root = ET.fromstring(z.read("word/webextensions/webextension1.xml"))
                for prop in we_root.iter():
                    if prop.tag.endswith("property") and prop.attrib.get("name") == "MENDELEY_CITATIONS":
                        arr = json.loads(prop.attrib.get("value", "[]"))
                        for cit in arr:
                            for item in cit.get("citationItems", []):
                                item_id = item.get("id")
                                if item_id and item_id not in self.items_by_id:
                                    self.items_by_id[item_id] = item

    def match_references(self, references: list[ReferenceEntry]) -> tuple[int, list[int]]:
        """Match each Markdown ReferenceEntry `[n]` to its Mendeley seed item by DOI or title."""
        self.ref_map.clear()
        unmatched: list[int] = []
        seed_items = list(self.items_by_id.values())

        for ref in references:
            ref_doi = _normalize_doi(ref.doi) if ref.doi else ""
            matched_item = None

            # 1. Exact DOI match
            if ref_doi:
                for it in seed_items:
                    it_doi = _normalize_doi(str(it.get("itemData", {}).get("DOI", "")))
                    if it_doi and it_doi == ref_doi:
                        matched_item = it
                        break

            # 2. Normalized title token overlap / containment match
            if matched_item is None:
                ref_tokens = _normalize_text_tokens(ref.title)
                ref_clean = re.sub(r"[^a-z0-9]+", " ", ref.title.lower()).strip()
                best_score = 0.0
                for it in seed_items:
                    it_title = str(it.get("itemData", {}).get("title", ""))
                    if not it_title:
                        continue
                    it_tokens = _normalize_text_tokens(it_title)
                    it_clean = re.sub(r"[^a-z0-9]+", " ", it_title.lower()).strip()
                    if not ref_tokens or not it_tokens:
                        continue
                    if ref_clean == it_clean:
                        score = 1.0
                    else:
                        inter = len(ref_tokens & it_tokens)
                        union = len(ref_tokens | it_tokens)
                        jaccard = inter / union
                        contain = inter / min(len(ref_tokens), len(it_tokens))
                        score = 0.6 * jaccard + 0.4 * contain
                    if score > best_score:
                        best_score = score
                        matched_item = it
                if best_score < 0.6:
                    matched_item = None

            if matched_item is not None:
                self.ref_map[ref.num] = matched_item
            else:
                unmatched.append(ref.num)

        return len(self.ref_map), unmatched

    def _next_sdt_id(self) -> int:
        while True:
            val = random.randint(100_000_000, 2_000_000_000)
            if val not in self._used_sdt_ids:
                self._used_sdt_ids.add(val)
                return val

    def _display_num(self, ref_num: int) -> int:
        if ref_num not in self._first_seen_order:
            self._first_seen_order[ref_num] = len(self._first_seen_order) + 1
        return self._first_seen_order[ref_num]

    def inject_sdt(
        self,
        paragraph,
        nums: list[int],
        bold: bool = False,
        italic: bool = False,
    ) -> bool:
        """Inject a live Mendeley Cite v3 `<w:sdt>` into `paragraph` if all `nums` are matched."""
        if not nums or any(n not in self.ref_map for n in nums):
            return False

        citation_items = [copy.deepcopy(self.ref_map[n]) for n in nums]
        disp_nums = [self._display_num(n) for n in nums]
        display_text = ", ".join(f"[{d}]" for d in disp_nums)
        citation_id = f"MENDELEY_CITATION_{uuid.uuid4()}"

        tag_payload = {
            "citationID": citation_id,
            "properties": {"noteIndex": 0},
            "isEdited": False,
            "manualOverride": {
                "isManuallyOverriden": False,
                "citeprocText": display_text,
                "manualOverrideText": "",
            },
            "citationItems": citation_items,
        }
        b64_payload = base64.b64encode(
            json.dumps(tag_payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        ).decode("ascii")
        tag_str = f"MENDELEY_CITATION_v3_{b64_payload}"

        sdt = OxmlElement("w:sdt")
        sdt_pr = OxmlElement("w:sdtPr")

        tag_el = OxmlElement("w:tag")
        tag_el.set(qn("w:val"), tag_str)
        sdt_pr.append(tag_el)

        id_el = OxmlElement("w:id")
        id_el.set(qn("w:val"), str(self._next_sdt_id()))
        sdt_pr.append(id_el)

        ph_el = OxmlElement("w:placeholder")
        dp_el = OxmlElement("w:docPart")
        dp_el.set(qn("w:val"), "DefaultPlaceholder_-1854013440")
        ph_el.append(dp_el)
        sdt_pr.append(ph_el)
        sdt.append(sdt_pr)

        sdt_content = OxmlElement("w:sdtContent")
        r_el = OxmlElement("w:r")
        if bold or italic:
            r_pr = OxmlElement("w:rPr")
            if bold:
                r_pr.append(OxmlElement("w:b"))
            if italic:
                r_pr.append(OxmlElement("w:i"))
            r_el.append(r_pr)
        t_el = OxmlElement("w:t")
        t_el.text = display_text
        r_el.append(t_el)
        sdt_content.append(r_el)
        sdt.append(sdt_content)

        paragraph._p.append(sdt)

        self.injected_webext_entries.append(
            {
                "citationID": citation_id,
                "properties": {"noteIndex": 0},
                "isEdited": False,
                "manualOverride": {
                    "isManuallyOverridden": False,
                    "citeprocText": display_text,
                    "manualOverrideText": "",
                },
                "citationTag": tag_str,
                "citationItems": citation_items,
            }
        )
        return True


def sync_mendeley_webextension(docx_path: Path, citations: list[dict]) -> None:
    """Sync MENDELEY_CITATIONS inside word/webextensions/webextension1.xml (removes stale template refs)."""
    we_member = "word/webextensions/webextension1.xml"
    with zipfile.ZipFile(docx_path, "r") as zin:
        if we_member not in zin.namelist():
            return
        files = {name: zin.read(name) for name in zin.namelist()}

    ET.register_namespace("we", "http://schemas.microsoft.com/office/webextensions/webextension/2010/11")
    ET.register_namespace("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")
    we_root = ET.fromstring(files[we_member])
    we_ns = "http://schemas.microsoft.com/office/webextensions/webextension/2010/11"

    props_el = we_root.find(f"{{{we_ns}}}properties")
    if props_el is None:
        props_el = ET.SubElement(we_root, f"{{{we_ns}}}properties")

    cit_prop = None
    style_prop = None
    for p in props_el.findall(f"{{{we_ns}}}property"):
        if p.attrib.get("name") == "MENDELEY_CITATIONS":
            cit_prop = p
        elif p.attrib.get("name") == "MENDELEY_CITATIONS_STYLE":
            style_prop = p

    if cit_prop is None:
        cit_prop = ET.SubElement(props_el, f"{{{we_ns}}}property", {"name": "MENDELEY_CITATIONS"})
    cit_prop.set("value", json.dumps(citations, separators=(",", ":"), ensure_ascii=False))

    if style_prop is None:
        style_prop = ET.SubElement(props_el, f"{{{we_ns}}}property", {"name": "MENDELEY_CITATIONS_STYLE"})
        style_prop.set(
            "value",
            json.dumps(
                {
                    "id": "https://www.zotero.org/styles/ieee",
                    "title": "IEEE Reference Guide version 11.29.2023",
                    "format": "numeric",
                    "defaultLocale": None,
                    "isLocaleCodeValid": True,
                },
                separators=(",", ":"),
            ),
        )

    files[we_member] = ET.tostring(we_root, encoding="utf-8", xml_declaration=True)
    with zipfile.ZipFile(docx_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in files.items():
            zout.writestr(name, data)


class NumberingHelper:
    """Manages native Word numbering for restarted TA List 1 items and native Symbol bullets."""

    def __init__(self, doc: Document, base_num_id: int = 5):
        self.doc = doc
        self.base_num_id = base_num_id
        self.numbering_el = doc.part.numbering_part.numbering_definitions._numbering
        self.abstract_num_id = self._find_abstract_num_id(base_num_id)
        self.next_num_id = self._max_num_id() + 1
        self.next_abstract_num_id = self._max_abstract_num_id() + 1
        self._bullet_num_id: int | None = None

    def _find_abstract_num_id(self, num_id: int) -> int:
        for num in self.numbering_el.findall(qn("w:num")):
            if num.get(qn("w:numId")) == str(num_id):
                abs_el = num.find(qn("w:abstractNumId"))
                if abs_el is not None:
                    return int(abs_el.get(qn("w:val")))
        return 0

    def _max_num_id(self) -> int:
        ids = [int(n.get(qn("w:numId"))) for n in self.numbering_el.findall(qn("w:num")) if n.get(qn("w:numId"))]
        return max(ids, default=10)

    def _max_abstract_num_id(self) -> int:
        ids = [
            int(a.get(qn("w:abstractNumId")))
            for a in self.numbering_el.findall(qn("w:abstractNum"))
            if a.get(qn("w:abstractNumId"))
        ]
        return max(ids, default=10)

    def _insert_abstract_num(self, abs_el) -> None:
        """Insert <w:abstractNum> strictly before the first <w:num> per OOXML schema order."""
        children = list(self.numbering_el)
        insert_idx = len(children)
        for idx, child in enumerate(children):
            if child.tag == qn("w:num"):
                insert_idx = idx
                break
        self.numbering_el.insert(insert_idx, abs_el)

    def create_restarted_num_id(self) -> int:
        new_id = self.next_num_id
        self.next_num_id += 1

        num_el = OxmlElement("w:num")
        num_el.set(qn("w:numId"), str(new_id))

        abs_el = OxmlElement("w:abstractNumId")
        abs_el.set(qn("w:val"), str(self.abstract_num_id))
        num_el.append(abs_el)

        lvl_ov = OxmlElement("w:lvlOverride")
        lvl_ov.set(qn("w:ilvl"), "0")
        start_ov = OxmlElement("w:startOverride")
        start_ov.set(qn("w:val"), "1")
        lvl_ov.append(start_ov)
        num_el.append(lvl_ov)

        self.numbering_el.append(num_el)
        return new_id

    def get_bullet_num_id(self) -> int:
        """Create (once) and return a genuine Word native Symbol-dot bullet numId."""
        if self._bullet_num_id is not None:
            return self._bullet_num_id

        abs_id = self.next_abstract_num_id
        self.next_abstract_num_id += 1

        abs_el = OxmlElement("w:abstractNum")
        abs_el.set(qn("w:abstractNumId"), str(abs_id))

        mlt = OxmlElement("w:multiLevelType")
        mlt.set(qn("w:val"), "hybridMultilevel")
        abs_el.append(mlt)

        # Level 0: top-level bullet (dot at ~0.62 cm, text at 1.25 cm = 709 twips)
        # Level 1: nested bullet under TA List 1 (dot at 1.25 cm = 709 twips, text at 1.89 cm = 1069 twips)
        # Level 2: deep nested bullet (dot at 1.89 cm, text at 2.52 cm = 1429 twips)
        bullet_levels = [
            (0, 709, 360),
            (1, 1069, 360),
            (2, 1429, 360),
        ]
        for ilvl, left_twips, hang_twips in bullet_levels:
            lvl = OxmlElement("w:lvl")
            lvl.set(qn("w:ilvl"), str(ilvl))

            start = OxmlElement("w:start")
            start.set(qn("w:val"), "1")
            lvl.append(start)

            num_fmt = OxmlElement("w:numFmt")
            num_fmt.set(qn("w:val"), "bullet")
            lvl.append(num_fmt)

            lvl_text = OxmlElement("w:lvlText")
            lvl_text.set(qn("w:val"), "\uf0b7")
            lvl.append(lvl_text)

            lvl_jc = OxmlElement("w:lvlJc")
            lvl_jc.set(qn("w:val"), "left")
            lvl.append(lvl_jc)

            ppr = OxmlElement("w:pPr")
            ind = OxmlElement("w:ind")
            ind.set(qn("w:left"), str(left_twips))
            ind.set(qn("w:hanging"), str(hang_twips))
            ppr.append(ind)
            lvl.append(ppr)

            rpr = OxmlElement("w:rPr")
            rfonts = OxmlElement("w:rFonts")
            rfonts.set(qn("w:ascii"), "Symbol")
            rfonts.set(qn("w:hAnsi"), "Symbol")
            rfonts.set(qn("w:hint"), "default")
            rpr.append(rfonts)
            lvl.append(rpr)

            abs_el.append(lvl)

        self._insert_abstract_num(abs_el)

        new_num_id = self.next_num_id
        self.next_num_id += 1
        num_el = OxmlElement("w:num")
        num_el.set(qn("w:numId"), str(new_num_id))
        abs_ref = OxmlElement("w:abstractNumId")
        abs_ref.set(qn("w:val"), str(abs_id))
        num_el.append(abs_ref)
        self.numbering_el.append(num_el)

        self._bullet_num_id = new_num_id
        return new_num_id


def apply_num_id(paragraph, num_id: int, ilvl: int = 0) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    existing = ppr.find(qn("w:numPr"))
    if existing is not None:
        ppr.remove(existing)
    num_pr = OxmlElement("w:numPr")
    ilvl_el = OxmlElement("w:ilvl")
    ilvl_el.set(qn("w:val"), str(ilvl))
    num_id_el = OxmlElement("w:numId")
    num_id_el.set(qn("w:val"), str(num_id))
    num_pr.append(ilvl_el)
    num_pr.append(num_id_el)
    ppr.append(num_pr)


def update_cover(doc: Document, title: str | None, author_nim: str | None, year: str | None) -> None:
    """Update cover fields in Section 1 without touching layout or STIKOM logo."""
    paras = doc.paragraphs[:20]
    if title and len(paras) > 0:
        _replace_para_text_keep_style(paras[0], title.strip())

    if author_nim:
        for idx in (11, 12, 13):
            if idx < len(paras) and "(" in paras[idx].text and ")" in paras[idx].text:
                _replace_para_text_keep_style(paras[idx], author_nim.strip())
                break

    if year:
        for idx in range(14, min(20, len(paras))):
            if "STIKOM" in paras[idx].text.upper():
                for run in paras[idx].runs:
                    if re.search(r"20\d{2}", run.text):
                        run.text = re.sub(r"20\d{2}", year, run.text)
                break


def _replace_para_text_keep_style(paragraph, new_text: str) -> None:
    if not paragraph.runs:
        paragraph.text = new_text
        return
    paragraph.runs[0].text = new_text
    for r in paragraph.runs[1:]:
        r.text = ""


def _find_closing_triple_star(text: str, start: int) -> int:
    idx = start
    n = len(text)
    while idx + 2 < n:
        if text[idx : idx + 3] == "***" and idx > start and not text[idx - 1].isspace():
            return idx
        idx += 1
    return -1


def _find_closing_double_star(text: str, start: int) -> int:
    """Find closing `**` while safely skipping paired nested `*...*` italic spans."""
    idx = start
    n = len(text)
    in_single = False
    while idx < n:
        if text[idx : idx + 3] == "***":
            if in_single and idx > start and not text[idx - 1].isspace():
                # First `*` closes nested italic; remaining `**` closes outer bold
                return idx + 1
            idx += 3
            continue
        if text[idx : idx + 2] == "**":
            if not in_single and idx > start and not text[idx - 1].isspace():
                return idx
            idx += 2
            continue
        if text[idx] == "*":
            if not in_single:
                if idx + 1 < n and not text[idx + 1].isspace():
                    in_single = True
            else:
                if idx > start and not text[idx - 1].isspace():
                    in_single = False
        idx += 1
    return -1


def _find_closing_single_star(text: str, start: int) -> int:
    """Find closing `*` while safely skipping paired nested `**...**` bold spans."""
    idx = start
    n = len(text)
    in_double = False
    while idx < n:
        if text[idx : idx + 2] == "**":
            if not in_double:
                if idx + 2 < n and not text[idx + 2].isspace():
                    in_double = True
            else:
                if idx > start and not text[idx - 1].isspace():
                    in_double = False
            idx += 2
            continue
        if text[idx] == "*":
            if not in_double and idx > start and not text[idx - 1].isspace():
                return idx
        idx += 1
    return -1


def _emit_run(
    paragraph,
    content: str,
    bold: bool = False,
    italic: bool = False,
    code: bool = False,
    highlight: bool = False,
) -> None:
    if not content:
        return
    run = paragraph.add_run(content)
    if bold:
        run.bold = True
    if italic:
        run.italic = True
    if code:
        run.font.name = "Consolas"
        run.font.size = Pt(10)
    if highlight:
        run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return run


def _expand_citation_nums(token: str) -> list[int]:
    """Expand `[1]`, `[6, 7]`, or `[6]–[8]` / `[6-8]` into ordered integer list."""
    inner = token.strip("[]")
    nums: list[int] = []
    for part in re.split(r"\s*,\s*", inner):
        rm = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", part)
        if rm:
            a, b = int(rm.group(1)), int(rm.group(2))
            nums.extend(range(a, b + 1) if a <= b else [a, b])
        else:
            nums.extend(int(x) for x in re.findall(r"\d+", part))
    return nums


def _emit_inline_recursive(
    paragraph,
    text: str,
    full_text: str,
    base_offset: int,
    bold: bool,
    italic: bool,
    highlight_citations: bool,
    current_section: str,
    occurrences: list[CitationOccurrence],
    mendeley_seed: MendeleySeedLibrary | None = None,
) -> None:
    """Recursive Markdown inline parser preserving nested bold+italic, code, and `[n]` citations."""
    n = len(text)
    i = 0
    buf: list[str] = []

    def flush() -> None:
        if buf:
            _emit_run(paragraph, "".join(buf), bold=bold, italic=italic)
            buf.clear()

    while i < n:
        ch = text[i]

        # 1. Triple asterisk: ***bold+italic***
        if text[i : i + 3] == "***" and i + 3 < n and not text[i + 3].isspace():
            close = _find_closing_triple_star(text, i + 3)
            if close != -1:
                flush()
                _emit_inline_recursive(
                    paragraph,
                    text[i + 3 : close],
                    full_text,
                    base_offset + i + 3,
                    True,
                    True,
                    highlight_citations,
                    current_section,
                    occurrences,
                    mendeley_seed,
                )
                i = close + 3
                continue

        # 2. Double asterisk: **bold** (supports nested *italic* inside)
        if text[i : i + 2] == "**" and i + 2 < n and not text[i + 2].isspace():
            close = _find_closing_double_star(text, i + 2)
            if close != -1:
                flush()
                _emit_inline_recursive(
                    paragraph,
                    text[i + 2 : close],
                    full_text,
                    base_offset + i + 2,
                    True,
                    italic,
                    highlight_citations,
                    current_section,
                    occurrences,
                    mendeley_seed,
                )
                i = close + 2
                continue

        # 3. Single asterisk: *italic* (supports nested **bold** inside)
        if ch == "*" and text[i : i + 2] != "**" and i + 1 < n and not text[i + 1].isspace():
            close = _find_closing_single_star(text, i + 1)
            if close != -1:
                flush()
                _emit_inline_recursive(
                    paragraph,
                    text[i + 1 : close],
                    full_text,
                    base_offset + i + 1,
                    bold,
                    True,
                    highlight_citations,
                    current_section,
                    occurrences,
                    mendeley_seed,
                )
                i = close + 1
                continue

        # 4. Inline code: `code`
        if ch == "`":
            close = text.find("`", i + 1)
            if close != -1:
                flush()
                _emit_run(paragraph, text[i + 1 : close], bold=bold, italic=italic, code=True)
                i = close + 1
                continue

        # 5. Typographic math subscript: R_ganjil, R_genap, S_max, etc.
        sub_m = re.match(r"([A-Za-z])_(ganjil|genap|max|min)\b", text[i:])
        if sub_m and (i == 0 or not text[i - 1].isalnum()):
            flush()
            _emit_run(paragraph, sub_m.group(1), bold=bold, italic=italic)
            r_sub = _emit_run(paragraph, sub_m.group(2), bold=bold, italic=italic)
            rPr = r_sub._r.get_or_add_rPr()
            va = OxmlElement("w:vertAlign")
            va.set(qn("w:val"), "subscript")
            rPr.append(va)
            i += len(sub_m.group(0))
            continue

        # 6. Citation marker: [1], [6]–[8], [1, 2]
        if ch == "[":
            cm = CITATION_RE.match(text, i)
            if cm:
                flush()
                token = cm.group(0)
                nums = _expand_citation_nums(token)
                injected = False
                if mendeley_seed is not None:
                    injected = mendeley_seed.inject_sdt(paragraph, nums, bold=bold, italic=italic)
                if not injected:
                    _emit_run(
                        paragraph,
                        token,
                        bold=bold,
                        italic=italic,
                        highlight=highlight_citations,
                    )
                abs_start = base_offset + cm.start()
                abs_end = base_offset + cm.end()
                snippet = _extract_sentence_snippet(full_text, abs_start, abs_end)
                occurrences.append(
                    CitationOccurrence(
                        marker=token,
                        nums=nums,
                        section=current_section,
                        snippet=snippet,
                    )
                )
                i = cm.end()
                continue

        buf.append(ch)
        i += 1

    flush()


def add_formatted_runs(
    paragraph,
    text: str,
    highlight_citations: bool,
    current_section: str,
    occurrences: list[CitationOccurrence],
    mendeley_seed: MendeleySeedLibrary | None = None,
) -> None:
    """Emit runs with recursive bold/italic/code formatting and live Mendeley SDTs or yellow `[n]` placeholders."""
    _emit_inline_recursive(
        paragraph=paragraph,
        text=text,
        full_text=text,
        base_offset=0,
        bold=False,
        italic=False,
        highlight_citations=highlight_citations,
        current_section=current_section,
        occurrences=occurrences,
        mendeley_seed=mendeley_seed,
    )


def _extract_sentence_snippet(text: str, start: int, end: int) -> str:
    clean = re.sub(r"\*+", "", text)
    # Approximate window around citation
    left = max(0, start - 65)
    right = min(len(clean), end + 55)
    snippet = clean[left:right].strip()
    if left > 0:
        snippet = "..." + snippet
    if right < len(clean):
        snippet = snippet + "..."
    return snippet


def _get_image_pixel_size(img_path: Path) -> tuple[int, int] | None:
    """Read PNG or JPEG pixel dimensions without requiring Pillow."""
    data = img_path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        w = int.from_bytes(data[16:20], "big")
        h = int.from_bytes(data[20:24], "big")
        return (w, h)
    if data[:2] == b"\xff\xd8":
        idx = 2
        while idx + 9 < len(data):
            if data[idx] != 0xFF:
                idx += 1
                continue
            marker = data[idx + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h = int.from_bytes(data[idx + 5 : idx + 7], "big")
                w = int.from_bytes(data[idx + 7 : idx + 9], "big")
                return (w, h)
            seg_len = int.from_bytes(data[idx + 2 : idx + 4], "big")
            if seg_len < 2:
                break
            idx += 2 + seg_len
    return None


def _compute_proportional_col_widths_cm(
    rows_data: list[list[str]], num_cols: int, total_cm: float = 14.0
) -> list[float]:
    """Compute balanced, readable column widths (in cm) summing exactly to total_cm."""
    import math

    headers = [rows_data[0][c] if c < len(rows_data[0]) else "" for c in range(num_cols)]
    month_re = re.compile(r"^(Jan|Feb|Mar|Apr|Mei|Jun|Jul|Agu|Sep|Okt|Nov|Des)\s+\d{4}$", re.I)

    fixed: dict[int, float] = {}
    flex_weights: dict[int, float] = {}

    for c in range(num_cols):
        hdr = re.sub(r"\*+", "", headers[c]).strip()
        hdr_low = hdr.lower()
        col_vals = [re.sub(r"\*+", "", r[c]).strip() for r in rows_data[1:] if c < len(r)]
        max_len = max([len(hdr)] + [len(v) for v in col_vals] or [1])
        avg_len = (sum(len(v) for v in col_vals) / len(col_vals)) if col_vals else len(hdr)

        if hdr_low in ("no", "no."):
            fixed[c] = 1.00
        elif hdr_low in ("skor", "kode", "teknik"):
            fixed[c] = 1.35
        elif hdr_low in ("lapisan", "muatan"):
            fixed[c] = 1.75
        elif hdr_low == "singkatan":
            fixed[c] = 2.10
        elif month_re.match(hdr):
            fixed[c] = 1.45
        else:
            # Weight combines typical and worst-case text length smoothly
            flex_weights[c] = max(1.0, math.sqrt(avg_len * 0.7 + max_len * 0.3))

    fixed_sum = sum(fixed.values())
    rem_cm = max(2.0, total_cm - fixed_sum)
    widths = [0.0] * num_cols
    for c, w in fixed.items():
        widths[c] = w

    if flex_weights:
        w_sum = sum(flex_weights.values())
        for c, wt in flex_weights.items():
            widths[c] = max(1.35, rem_cm * (wt / w_sum))

    # Normalize exactly to total_cm
    scale = total_cm / sum(widths)
    widths = [round(w * scale, 2) for w in widths]
    diff = round(total_cm - sum(widths), 2)
    widest_idx = max(range(num_cols), key=lambda idx: widths[idx])
    widths[widest_idx] = round(widths[widest_idx] + diff, 2)
    return widths


def _append_tc_field(paragraph, label: str, flag: str = "R") -> None:
    """Insert hidden Word TC field (`{ TC "<label>" \\f <flag> \\l "1" }`) for DAFTAR RUMUS."""
    r_begin = OxmlElement("w:r")
    fc_begin = OxmlElement("w:fldChar")
    fc_begin.set(qn("w:fldCharType"), "begin")
    r_begin.append(fc_begin)

    r_instr = OxmlElement("w:r")
    instr = OxmlElement("w:instrText")
    instr.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    instr.text = f' TC "{label}" \\f {flag} \\l "1" '
    r_instr.append(instr)

    r_end = OxmlElement("w:r")
    fc_end = OxmlElement("w:fldChar")
    fc_end.set(qn("w:fldCharType"), "end")
    r_end.append(fc_end)

    paragraph._p.append(r_begin)
    paragraph._p.append(r_instr)
    paragraph._p.append(r_end)


def _append_seq_field(paragraph, seq_name: str, cached_value: str) -> None:
    """Insert native Word SEQ field (`{ SEQ <seq_name> \\* ARABIC \\s 1 }`) with cached display value."""
    r_begin = OxmlElement("w:r")
    fc_begin = OxmlElement("w:fldChar")
    fc_begin.set(qn("w:fldCharType"), "begin")
    r_begin.append(fc_begin)

    r_instr = OxmlElement("w:r")
    instr = OxmlElement("w:instrText")
    instr.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    instr.text = f" SEQ {seq_name} \\* ARABIC \\s 1 "
    r_instr.append(instr)

    r_sep = OxmlElement("w:r")
    fc_sep = OxmlElement("w:fldChar")
    fc_sep.set(qn("w:fldCharType"), "separate")
    r_sep.append(fc_sep)

    r_val = OxmlElement("w:r")
    t_val = OxmlElement("w:t")
    t_val.text = str(cached_value)
    r_val.append(t_val)

    r_end = OxmlElement("w:r")
    fc_end = OxmlElement("w:fldChar")
    fc_end.set(qn("w:fldCharType"), "end")
    r_end.append(fc_end)

    paragraph._p.append(r_begin)
    paragraph._p.append(r_instr)
    paragraph._p.append(r_sep)
    paragraph._p.append(r_val)
    paragraph._p.append(r_end)


def normalize_toc_styles(doc: Document) -> None:
    """Fix inherited Normal firstLine=1.25cm & Justify on TOC1–3 and TableofFigures so wrapped entries keep hanging indent and right dot-leaders."""
    # Exact OOXML twips aligned with Section 2 (A4 3-3 cm margins -> 15 cm text width, right tab 8488 dxa):
    # - TOC1: flush-left (0 cm)
    # - TOC2: Line 1 at 928 dxa (1.64 cm), Line 2+ at 1540 dxa (2.72 cm) matching Word's TOC2 left tab stop
    # - TOC3: Line 1 at 1149 dxa (2.03 cm), Line 2+ at 1858 dxa (3.28 cm) matching Word's TOC3 left tab stop
    # - TableofFigures: flush-left (0 cm) so multi-line Tabel/Gambar/Rumus captions keep full dot-leaders
    specs = {
        "TOC1": {"left": "0", "firstLine": "0", "right": "454"},
        "TOC2": {"left": "1540", "hanging": "612", "right": "454"},
        "TOC3": {"left": "1858", "hanging": "709", "right": "454"},
        "TableofFigures": {"left": "0", "firstLine": "0", "right": "454"},
    }
    styles_root = doc.styles.element
    for st in styles_root.findall(qn("w:style")):
        sid = st.get(qn("w:styleId"))
        if sid not in specs:
            continue
        pPr = st.find(qn("w:pPr"))
        if pPr is None:
            pPr = OxmlElement("w:pPr")
            st.append(pPr)
        spacing = pPr.find(qn("w:spacing"))
        if spacing is None:
            spacing = OxmlElement("w:spacing")
            pPr.append(spacing)
        spacing.set(qn("w:after"), "100")
        ind = pPr.find(qn("w:ind"))
        if ind is None:
            ind = OxmlElement("w:ind")
            pPr.append(ind)
        for attr in ("w:left", "w:right", "w:firstLine", "w:hanging"):
            ind.attrib.pop(qn(attr), None)
        for k, v in specs[sid].items():
            ind.set(qn(f"w:{k}"), v)
        jc = pPr.find(qn("w:jc"))
        if jc is None:
            jc = OxmlElement("w:jc")
            pPr.append(jc)
        jc.set(qn("w:val"), "left")


def mark_template_fields_dirty(doc: Document) -> None:
    """Normalize TOF fields (strip conflicting \\t "Caption"), flag fields dirty, and enable updateFields."""
    for instr in doc.element.body.iter(qn("w:instrText")):
        txt = instr.text or ""
        if "TOC" in txt and '\\t "Caption"' in txt and ('\\c "Tabel"' in txt or '\\c "Gambar"' in txt):
            instr.text = txt.replace('\\t "Caption" ', "").replace('\\t "Caption"', "")
    for fc in doc.element.body.iter(qn("w:fldChar")):
        if fc.get(qn("w:fldCharType")) == "begin":
            fc.set(qn("w:dirty"), "true")
    settings_el = doc.settings.element
    upd = settings_el.find(qn("w:updateFields"))
    if upd is None:
        upd = OxmlElement("w:updateFields")
        settings_el.append(upd)
    upd.set(qn("w:val"), "true")


def add_markdown_table(
    doc: Document,
    table_lines: list[str],
    highlight_citations: bool,
    current_section: str,
    occurrences: list[CitationOccurrence],
    mendeley_seed: MendeleySeedLibrary | None = None,
) -> None:
    rows_data: list[list[str]] = []
    col_aligns: list[WD_ALIGN_PARAGRAPH] = []
    for line in table_lines:
        stripped = line.strip().strip("|")
        cells = [c.strip() for c in stripped.split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            col_aligns = []
            for c in cells:
                if c.startswith(":") and c.endswith(":"):
                    col_aligns.append(WD_ALIGN_PARAGRAPH.CENTER)
                elif c.endswith(":"):
                    col_aligns.append(WD_ALIGN_PARAGRAPH.RIGHT)
                else:
                    col_aligns.append(WD_ALIGN_PARAGRAPH.LEFT)
            continue
        rows_data.append(cells)

    if not rows_data:
        return

    num_cols = max(len(r) for r in rows_data)
    col_widths_cm = _compute_proportional_col_widths_cm(rows_data, num_cols, total_cm=14.0)
    col_widths_dxa = [int(round(w * 566.929)) for w in col_widths_cm]
    total_dxa = sum(col_widths_dxa)

    table = doc.add_table(rows=len(rows_data), cols=num_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.style = "Table Grid"

    tblPr = table._tbl.tblPr
    for tag_name in ("w:tblW", "w:tblLayout"):
        old = tblPr.find(qn(tag_name))
        if old is not None:
            tblPr.remove(old)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)
    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    tblGrid = table._tbl.tblGrid
    for old_col in list(tblGrid):
        tblGrid.remove(old_col)
    for dxa in col_widths_dxa:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(dxa))
        tblGrid.append(gc)

    for r_idx, row in enumerate(rows_data):
        tr = table.rows[r_idx]._tr
        trPr = tr.get_or_add_trPr()
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))
        if r_idx == 0 and trPr.find(qn("w:tblHeader")) is None:
            trPr.append(OxmlElement("w:tblHeader"))
        for c_idx in range(num_cols):
            val = row[c_idx] if c_idx < len(row) else ""
            cell = table.cell(r_idx, c_idx)
            tcPr = cell._tc.get_or_add_tcPr()
            old_tcW = tcPr.find(qn("w:tcW"))
            if old_tcW is not None:
                tcPr.remove(old_tcW)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(col_widths_dxa[c_idx]))
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)

            p = cell.paragraphs[0]
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.15
            if r_idx == 0:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif c_idx < len(col_aligns):
                p.alignment = col_aligns[c_idx]
            add_formatted_runs(p, val, highlight_citations, current_section, occurrences, mendeley_seed)
            for r_el in p._p.iter(qn("w:r")):
                rPr = r_el.find(qn("w:rPr"))
                if rPr is None:
                    rPr = OxmlElement("w:rPr")
                    r_el.insert(0, rPr)
                rFonts = rPr.find(qn("w:rFonts"))
                if rFonts is None:
                    rFonts = OxmlElement("w:rFonts")
                    rPr.append(rFonts)
                rFonts.set(qn("w:ascii"), "Arial")
                rFonts.set(qn("w:hAnsi"), "Arial")
                rFonts.set(qn("w:cs"), "Arial")
                for sz_tag in ("w:sz", "w:szCs"):
                    sz_el = rPr.find(qn(sz_tag))
                    if sz_el is None:
                        sz_el = OxmlElement(sz_tag)
                        rPr.append(sz_el)
                    sz_el.set(qn("w:val"), "20")
                if r_idx == 0 and rPr.find(qn("w:b")) is None:
                    rPr.append(OxmlElement("w:b"))
            if r_idx == 0:
                shd = OxmlElement("w:shd")
                shd.set(qn("w:fill"), "E8E8E8")
                tcPr.append(shd)


def parse_ieee_reference(num: int, raw: str) -> ReferenceEntry:
    """Parse an IEEE-formatted reference line into BibTeX-ready fields."""
    # Extract title inside curly or straight quotes
    title_m = re.search(r"[“\"]([^”\"]+)[”\"]", raw)
    title = title_m.group(1).rstrip(",.") if title_m else raw
    authors_raw = raw[: title_m.start()].strip().rstrip(",") if title_m else ""
    rest = raw[title_m.end() :].strip().lstrip(",") if title_m else ""

    # Normalize authors for BibTeX ("and" separated)
    authors_clean = re.sub(r"\*et al\.\*", "and others", authors_raw)
    authors_clean = re.sub(r"\bet al\.", "and others", authors_clean)
    authors_clean = re.sub(r",\s+and\s+", " and ", authors_clean)
    authors_clean = re.sub(r",\s+", " and ", authors_clean)
    authors_clean = re.sub(r"\s+and\s+and\s+", " and ", authors_clean)

    # Venue inside *...*
    venue_m = re.search(r"\*([^*]+)\*", rest)
    venue = venue_m.group(1).rstrip(",.") if venue_m else ""

    vol_m = re.search(r"vol\.\s*([0-9A-Za-z-]+)", rest, re.IGNORECASE)
    no_m = re.search(r"no\.\s*([0-9A-Za-z-]+)", rest, re.IGNORECASE)
    pp_m = re.search(r"pp?\.\s*([0-9–-]+)", rest, re.IGNORECASE)
    date_m = re.search(
        r"\b(Jan\.?|Feb\.?|Mar\.?|Apr\.?|May|Jun\.?|Jul\.?|Aug\.?|Sep\.?|Oct\.?|Nov\.?|Dec\.?)\s+(20\d{2}|19\d{2})",
        rest,
    )
    year_m = re.search(r"\b(20\d{2}|19\d{2})\b", rest)
    doi_m = re.search(r"doi:\s*([^\s,]+)", rest, re.IGNORECASE)
    url_m = re.search(r"(https?://[^\s,]+)", rest)

    return ReferenceEntry(
        num=num,
        raw=raw,
        authors=authors_clean or "Unknown",
        title=title,
        venue=venue,
        volume=vol_m.group(1) if vol_m else "",
        number=no_m.group(1) if no_m else "",
        pages=pp_m.group(1).replace("–", "--") if pp_m else "",
        month=date_m.group(1).rstrip(".") if date_m else "",
        year=(date_m.group(2) if date_m else (year_m.group(1) if year_m else "")),
        doi=doi_m.group(1).rstrip(".") if doi_m else "",
        url=url_m.group(1).rstrip(".") if url_m else "",
    )


def write_bibtex(refs: list[ReferenceEntry], bib_path: Path) -> None:
    bib_path.parent.mkdir(parents=True, exist_ok=True)
    blocks: list[str] = []
    for r in refs:
        first_surname = re.sub(r"[^a-zA-Z]", "", r.authors.split(" and ")[0].split()[-1]).lower() or "ref"
        citekey = f"{first_surname}{r.year or 'nd'}_{r.num}"
        fields = [
            f"  author  = {{{r.authors}}}",
            f"  title   = {{{{{r.title}}}}}",
        ]
        if r.venue:
            fields.append(f"  journal = {{{r.venue}}}")
        if r.volume:
            fields.append(f"  volume  = {{{r.volume}}}")
        if r.number:
            fields.append(f"  number  = {{{r.number}}}")
        if r.pages:
            fields.append(f"  pages   = {{{r.pages}}}")
        if r.month:
            fields.append(f"  month   = {{{r.month}}}")
        if r.year:
            fields.append(f"  year    = {{{r.year}}}")
        if r.doi:
            fields.append(f"  doi     = {{{r.doi}}}")
        if r.url:
            fields.append(f"  url     = {{{r.url}}}")
        blocks.append(f"@article{{{citekey},\n" + ",\n".join(fields) + "\n}")
    bib_path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def write_mendeley_guide(
    refs: list[ReferenceEntry],
    occurrences: list[CitationOccurrence],
    guide_path: Path,
    docx_name: str,
    bib_name: str,
) -> None:
    guide_path.parent.mkdir(parents=True, exist_ok=True)
    ref_map = {r.num: r for r in refs}
    lines = [
        f"# Panduan Pemasangan Sitasi Mendeley — `{docx_name}`",
        "",
        "## Langkah Cepat di Microsoft Word",
        f"1. Buka **Mendeley Reference Manager** → *drag-and-drop* file `{bib_name}` ke koleksi TA Anda (seluruh {len(refs)} referensi otomatis masuk beserta DOI/metadata).",
        f"2. Buka `{docx_name}` di **Microsoft Word**. Jika muncul prompt *Update Fields*, klik **Yes** (atau tekan `Ctrl+A` lalu `F9` untuk memperbarui Daftar Isi).",
        "3. Pastikan gaya sitasi di tab **References → Mendeley Cite → Citation Settings** sudah diatur ke **IEEE** (atau gaya sesuai ketentuan pembimbing).",
        "4. Ikuti tabel di bawah: tekan `Ctrl+F` untuk mencari penanda sorotan kuning (`[1]`, `[2]`, dst.), blok penanda tersebut, lalu klik **Insert Citation** di Mendeley Cite.",
        "5. Setelah semua sitasi terpasang, lompat ke halaman **DAFTAR PUSTAKA**, klik baris sorotan kuning, lalu pilih **Mendeley Cite → More (`...`) → Insert Bibliography** dan hapus teks instruksinya.",
        "",
        "## Daftar Penempatan Sitasi (Urut Muncul di Dokumen)",
        "",
        "| No | Penanda | Subbab | Cuplikan Kalimat (`Ctrl+F`) | Referensi di Mendeley |",
        "| :---: | :---: | :--- | :--- | :--- |",
    ]
    for idx, occ in enumerate(occurrences, 1):
        ref_descs = []
        for n in occ.nums:
            r = ref_map.get(n)
            if r:
                short_title = r.title[:65] + ("..." if len(r.title) > 65 else "")
                doi_part = f" (`{r.doi}`)" if r.doi else ""
                ref_descs.append(f"**[{n}]** {short_title} ({r.year}){doi_part}")
            else:
                ref_descs.append(f"**[{n}]** *(belum ada di Daftar Pustaka)*")
        snippet_safe = occ.snippet.replace("|", "\\|")
        lines.append(f"| {idx} | `{occ.marker}` | {occ.section} | {snippet_safe} | {'; '.join(ref_descs)} |")

    if refs:
        lines.extend(["", "## Daftar Referensi Lengkap", ""])
        for r in refs:
            lines.append(f"- **[{r.num}]** {r.raw}")

    guide_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_docx(
    md_path: Path,
    out_docx: Path,
    template_path: Path,
    highlight_citations: bool = True,
    bib_path: Path | None = None,
    guide_path: Path | None = None,
    mendeley_seed_path: Path | None = None,
) -> None:
    if not md_path.exists():
        raise FileNotFoundError(f"Markdown input not found: {md_path}")
    if not template_path.exists():
        raise FileNotFoundError(
            f"Template not found: {template_path}. Run prepare_template.py first."
        )

    raw_lines = md_path.read_text(encoding="utf-8").splitlines()

    # Split cover header (before first `# BAB`) from main body
    first_bab_idx = 0
    for idx, line in enumerate(raw_lines):
        if BAB_RE.match(line.strip()):
            first_bab_idx = idx
            break

    cover_title: str | None = None
    cover_author_nim: str | None = None
    cover_year: str | None = None
    for line in raw_lines[:first_bab_idx]:
        s = line.strip()
        if s.startswith("# ") and not BAB_RE.match(s) and "DAFTAR PUSTAKA" not in s.upper():
            cover_title = s[2:].strip()
        elif AUTHOR_NIM_RE.match(s):
            cover_author_nim = AUTHOR_NIM_RE.match(s).group(1).strip()
        elif YEAR_RE.match(s):
            cover_year = YEAR_RE.match(s).group(1)

    body_lines = raw_lines[first_bab_idx:]

    # Pre-scan `# DAFTAR PUSTAKA` references before emitting body so `--mendeley-seed` can resolve `[1]..[N]`
    references: list[ReferenceEntry] = []
    pre_in_refs = False
    for line in body_lines:
        s = line.strip()
        if re.match(r"^#\s+DAFTAR\s+PUSTAKA\s*$", s, re.IGNORECASE):
            pre_in_refs = True
            continue
        if pre_in_refs:
            rm = REF_LINE_RE.match(s)
            if rm:
                references.append(parse_ieee_reference(int(rm.group(1)), rm.group(2).strip()))

    mendeley_seed: MendeleySeedLibrary | None = None
    matched_ref_count = 0
    unmatched_refs: list[int] = []
    if mendeley_seed_path is not None:
        mendeley_seed = MendeleySeedLibrary(mendeley_seed_path)
        matched_ref_count, unmatched_refs = mendeley_seed.match_references(references)

    doc = Document(str(template_path))
    mark_template_fields_dirty(doc)
    normalize_toc_styles(doc)
    update_cover(doc, cover_title, cover_author_nim, cover_year)
    num_helper = NumberingHelper(doc, base_num_id=5)

    occurrences: list[CitationOccurrence] = []

    current_section = "BAB I"
    bab_count = 0
    in_references = False
    in_ordered_list = False
    current_list_num_id: int | None = None
    last_list_para = None
    just_emitted_table = False

    i = 0
    while i < len(body_lines):
        raw_line = body_lines[i]
        stripped = raw_line.strip()

        # Skip blank lines or horizontal rules
        if not stripped or stripped == "---":
            if stripped == "---":
                in_ordered_list = False
                last_list_para = None
            i += 1
            continue

        # DAFTAR PUSTAKA section (NO empty TA Judul BAB spacer -> prevents blank Navigation Pane heading)
        if re.match(r"^#\s+DAFTAR\s+PUSTAKA\s*$", stripped, re.IGNORECASE):
            in_references = True
            in_ordered_list = False
            last_list_para = None
            current_section = "DAFTAR PUSTAKA"

            p_dp = doc.add_paragraph("DAFTAR PUSTAKA", style="TA Judul BAB")
            p_dp.paragraph_format.page_break_before = True
            p_dp.paragraph_format.space_before = Pt(0)
            p_dp.paragraph_format.space_after = Pt(18)

            if highlight_citations or mendeley_seed is not None:
                p_hint = doc.add_paragraph(style="Normal")
                p_hint.paragraph_format.first_line_indent = Cm(0)
                p_hint.alignment = WD_ALIGN_PARAGRAPH.LEFT
                r_hint = p_hint.add_run(
                    "[TEMPAT DAFTAR PUSTAKA MENDELEY: Klik di sini -> Mendeley Cite -> More (...) -> Insert Bibliography, lalu hapus baris sorotan kuning ini]"
                )
                r_hint.font.highlight_color = WD_COLOR_INDEX.YELLOW
                r_hint.italic = True
            i += 1
            continue

        # Skip reference lines inside DAFTAR PUSTAKA (already pre-scanned into `references`)
        if in_references:
            i += 1
            continue

        # BAB Heading (`# BAB I PENDAHULUAN`)
        # Unified single Heading 1 with Shift+Enter (`<w:br/>`) so Word Navigation Pane & TOC
        # show ONE clean `BAB I PENDAHULUAN` entry (never split across 2 headings, never an empty spacer).
        bab_m = BAB_RE.match(stripped)
        if bab_m:
            bab_count += 1
            in_ordered_list = False
            last_list_para = None
            bab_title = bab_m.group(1).strip()
            current_section = f"BAB {bab_count} {bab_title}"

            p_h1 = doc.add_paragraph(style="Heading 1")
            p_h1.paragraph_format.first_line_indent = Cm(0)
            p_h1.paragraph_format.space_before = Pt(0)
            p_h1.paragraph_format.space_after = Pt(18)
            if bab_count > 1:
                p_h1.paragraph_format.page_break_before = True
            r_brk = p_h1.add_run(" ")
            r_brk.add_break()
            p_h1.add_run(bab_title)
            i += 1
            continue

        # Subbab (`## 1.1 Latar Belakang`)
        sub_m = SUBBAB_RE.match(stripped)
        if sub_m:
            in_ordered_list = False
            last_list_para = None
            sub_title = sub_m.group(1).strip()
            current_section = stripped.lstrip("#").strip()
            p_sub = doc.add_paragraph(style="TA Subbab")
            if just_emitted_table:
                p_sub.paragraph_format.space_before = Pt(14)
                just_emitted_table = False
            add_formatted_runs(p_sub, sub_title, highlight_citations, current_section, occurrences, mendeley_seed)
            i += 1
            continue

        # Sub-subbab (`### 2.3.1 ...`)
        subsub_m = SUBSUBBAB_RE.match(stripped)
        if subsub_m:
            in_ordered_list = False
            last_list_para = None
            subsub_title = subsub_m.group(1).strip()
            current_section = stripped.lstrip("#").strip()
            p_subsub = doc.add_paragraph(style="TA Subsubbab")
            if just_emitted_table:
                p_subsub.paragraph_format.space_before = Pt(14)
                just_emitted_table = False
            add_formatted_runs(p_subsub, subsub_title, highlight_citations, current_section, occurrences, mendeley_seed)
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and "|" in stripped[1:]:
            in_ordered_list = False
            last_list_para = None
            tbl_block: list[str] = []
            while i < len(body_lines) and body_lines[i].strip().startswith("|"):
                tbl_block.append(body_lines[i])
                i += 1
            add_markdown_table(doc, tbl_block, highlight_citations, current_section, occurrences, mendeley_seed)
            just_emitted_table = True
            continue

        # Ordered List (`1. ...`)
        ord_m = ORDERED_RE.match(stripped)
        if ord_m:
            if not in_ordered_list:
                current_list_num_id = num_helper.create_restarted_num_id()
                in_ordered_list = True
            p = doc.add_paragraph(style="TA List 1")
            if just_emitted_table:
                p.paragraph_format.space_before = Pt(12)
                just_emitted_table = False
            if current_list_num_id is not None:
                apply_num_id(p, current_list_num_id, ilvl=0)
            add_formatted_runs(p, ord_m.group(2).strip(), highlight_citations, current_section, occurrences, mendeley_seed)
            last_list_para = p
            i += 1
            continue

        # Nested bullet (`   - ...`) under an ordered list item -> native Word Symbol bullet (ilvl=1)
        nb_m = NESTED_BULLET_RE.match(raw_line)
        if nb_m and in_ordered_list:
            bullet_num_id = num_helper.get_bullet_num_id()
            p = doc.add_paragraph(style="List Paragraph")
            apply_num_id(p, bullet_num_id, ilvl=1)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_formatted_runs(p, nb_m.group(2).strip(), highlight_citations, current_section, occurrences, mendeley_seed)
            last_list_para = p
            i += 1
            continue

        # Continuation indented line under an ordered item (e.g. Sistematika Penulisan)
        # Emit as a separate indented Normal paragraph (NEVER `<w:br/>` inside a justified list item,
        # which causes Word to stretch the preceding line across the full page width).
        cont_m = CONT_INDENT_RE.match(raw_line)
        if cont_m and in_ordered_list and last_list_para is not None:
            p_cont = doc.add_paragraph(style="Normal")
            p_cont.paragraph_format.left_indent = Cm(1.25)
            p_cont.paragraph_format.first_line_indent = Cm(0)
            p_cont.paragraph_format.space_before = Pt(0)
            p_cont.paragraph_format.space_after = Pt(0)
            p_cont.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_formatted_runs(p_cont, cont_m.group(2).strip(), highlight_citations, current_section, occurrences, mendeley_seed)
            last_list_para = p_cont
            i += 1
            continue

        # Top-level bullet (`- ...`) -> native Word Symbol bullet (ilvl=0)
        tb_m = TOP_BULLET_RE.match(stripped)
        if tb_m:
            in_ordered_list = False
            bullet_num_id = num_helper.get_bullet_num_id()
            p = doc.add_paragraph(style="List Paragraph")
            apply_num_id(p, bullet_num_id, ilvl=0)
            p.paragraph_format.space_before = Pt(12) if just_emitted_table else Pt(0)
            just_emitted_table = False
            p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            add_formatted_runs(p, tb_m.group(1).strip(), highlight_citations, current_section, occurrences, mendeley_seed)
            last_list_para = p
            i += 1
            continue

        # Markdown Image (`![alt](relative/path.png)`) -> centered embedded figure
        img_m = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if img_m:
            in_ordered_list = False
            last_list_para = None
            just_emitted_table = False
            rel_img = img_m.group(2).strip()
            img_path = (md_path.parent / rel_img).resolve()
            if not img_path.exists():
                raise FileNotFoundError(f"Referenced Markdown image not found: {img_path}")
            p_img = doc.add_paragraph(style="Normal")
            p_img.paragraph_format.first_line_indent = Cm(0)
            p_img.paragraph_format.space_before = Pt(6)
            p_img.paragraph_format.space_after = Pt(4)
            p_img.paragraph_format.keep_with_next = True
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            dims = _get_image_pixel_size(img_path)
            max_w_cm = 13.0
            max_h_cm = 16.5
            if dims and dims[0] > 0 and dims[1] > 0:
                w_px, h_px = dims
                aspect = h_px / w_px
                target_w = max_w_cm
                if target_w * aspect > max_h_cm:
                    target_w = max_h_cm / aspect
                p_img.add_run().add_picture(str(img_path), width=Cm(round(target_w, 2)))
            else:
                p_img.add_run().add_picture(str(img_path), width=Cm(max_w_cm))
            i += 1
            continue

        # Formula line (`Rumus X.Y: <expression>`) -> centered equation + right-aligned `(Rumus X.Y)` + TC \f R
        rumus_m = re.match(r"^Rumus\s+(\d+\.\d+)\s*:\s*(.+)$", stripped)
        if rumus_m:
            in_ordered_list = False
            last_list_para = None
            rumus_num = rumus_m.group(1).strip()
            rumus_expr = rumus_m.group(2).strip()
            p = doc.add_paragraph(style="Normal")
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.tab_stops.add_tab_stop(Cm(7.0), WD_TAB_ALIGNMENT.CENTER)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(14.0), WD_TAB_ALIGNMENT.RIGHT)
            p.add_run("\t")
            add_formatted_runs(p, rumus_expr, highlight_citations, current_section, occurrences, mendeley_seed)
            r_num = p.add_run(f"\t(Rumus {rumus_num})")
            r_num.font.name = "Arial"
            r_num.font.size = Pt(11)
            _append_tc_field(p, f"(Rumus {rumus_num})", flag="R")
            i += 1
            continue

        # Table/Figure source line (`Sumber: ...`)
        if re.match(r"^Sumber\s*:", stripped):
            in_ordered_list = False
            last_list_para = None
            p = doc.add_paragraph(style="Normal")
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.space_before = Pt(4) if just_emitted_table else Pt(2)
            p.paragraph_format.space_after = Pt(10)
            just_emitted_table = False
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_formatted_runs(p, stripped, highlight_citations, current_section, occurrences, mendeley_seed)
            for r_el in p._p.iter(qn("w:r")):
                rPr = r_el.find(qn("w:rPr"))
                if rPr is None:
                    rPr = OxmlElement("w:rPr")
                    r_el.insert(0, rPr)
                for sz_tag in ("w:sz", "w:szCs"):
                    sz_el = rPr.find(qn(sz_tag))
                    if sz_el is None:
                        sz_el = OxmlElement(sz_tag)
                        rPr.append(sz_el)
                    sz_el.set(qn("w:val"), "20")
            i += 1
            continue

        # Caption line (`Tabel X.Y ...` or `Gambar X.Y ...`) -> native Word SEQ field for auto-updating Lists
        cap_m = re.match(r"^(Tabel|Gambar)\s+(\d+)\.(\d+)(.*)$", stripped)
        if cap_m:
            in_ordered_list = False
            last_list_para = None
            just_emitted_table = False
            kind, chap_num, seq_num, rest = (
                cap_m.group(1),
                cap_m.group(2),
                cap_m.group(3),
                cap_m.group(4),
            )
            p = doc.add_paragraph(style="Caption")
            p.paragraph_format.first_line_indent = Cm(0)
            if kind == "Tabel":
                p.paragraph_format.space_before = Pt(10)
                p.paragraph_format.keep_with_next = True
            else:
                p.paragraph_format.space_after = Pt(12)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _emit_run(p, f"{kind} {chap_num}.")
            _append_seq_field(p, kind, seq_num)
            if rest:
                add_formatted_runs(p, rest, highlight_citations, current_section, occurrences, mendeley_seed)
            i += 1
            continue

        # Regular Normal paragraph
        in_ordered_list = False
        last_list_para = None
        p = doc.add_paragraph(style="Normal")
        if just_emitted_table:
            p.paragraph_format.space_before = Pt(12)
            just_emitted_table = False
        add_formatted_runs(p, stripped, highlight_citations, current_section, occurrences, mendeley_seed)
        i += 1

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_docx))

    # Sync Mendeley Cite webextension metadata (clears stale template refs or writes newly injected v3 citations)
    sync_mendeley_webextension(
        out_docx,
        mendeley_seed.injected_webext_entries if mendeley_seed is not None else [],
    )

    # Automatic post-build quality gate (prevents leaked `*`, stretched justified breaks, empty headings, or fake bullets)
    from read_docx import read_docx as verify_docx_file

    verify_rc = verify_docx_file(out_docx, summary_only=True, comments_only=False, verify=True)
    if verify_rc != 0:
        raise RuntimeError(
            f"Post-build DOCX quality verification failed (exit code {verify_rc}) for {out_docx}"
        )

    resolved_bib = bib_path or out_docx.with_name("references.bib")
    resolved_guide = guide_path or out_docx.with_name("panduan-mendeley.md")

    if references:
        write_bibtex(references, resolved_bib)
    if occurrences or references:
        write_mendeley_guide(references, occurrences, resolved_guide, out_docx.name, resolved_bib.name)

    print(f"Built DOCX : {out_docx}")
    print(f"  BAB count           : {bab_count}")
    if mendeley_seed is not None:
        print(
            f"  Live Mendeley SDTs  : {len(mendeley_seed.injected_webext_entries)}/{len(occurrences)} "
            f"(seed matched {matched_ref_count}/{len(references)} refs"
            f"{', unmatched=' + str(unmatched_refs) if unmatched_refs else ''})"
        )
    else:
        print(f"  Citations marked    : {len(occurrences)} (highlight={'ON' if highlight_citations else 'OFF'})")
    print(f"  References parsed   : {len(references)}")
    if references:
        print(f"  BibTeX generated    : {resolved_bib}")
    if occurrences or references:
        print(f"  Mendeley guide      : {resolved_guide}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build STIKOM Bali proposal DOCX from Markdown.")
    parser.add_argument("input_md", type=Path, help="Input Markdown file (e.g., Draft-Proposal-BAB1.md)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output .docx path (e.g., ta/output/Draft-Proposal-BAB1.docx)")
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE, help="Clean STIKOM .docx template")
    parser.add_argument("--no-highlight", action="store_true", help="Disable yellow citation highlighting")
    parser.add_argument("--mendeley-seed", type=Path, default=None, help="Optional Word file containing Mendeley Cite citations to inject live v3 SDTs automatically")
    parser.add_argument("--bib", type=Path, default=None, help="Optional custom output path for references.bib")
    parser.add_argument("--guide", type=Path, default=None, help="Optional custom output path for panduan-mendeley.md")
    args = parser.parse_args()

    build_docx(
        md_path=args.input_md,
        out_docx=args.output,
        template_path=args.template,
        highlight_citations=not args.no_highlight,
        bib_path=args.bib,
        guide_path=args.guide,
        mendeley_seed_path=args.mendeley_seed,
    )


if __name__ == "__main__":
    main()
