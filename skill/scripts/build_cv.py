#!/usr/bin/env python3
"""
build_cv.py - Render a JSON CV payload into the London Business School CV format (.docx).

Usage:
    python3 build_cv.py input.json output.docx [--paper A4|Letter] [--no-autofit] [--pdf]

The formatting produced here is locked to the LBS Career Centre template:
  - Arial throughout, black only
  - 10pt body, 11pt bold name
  - Bold ALL-CAPS section headings with a single bottom rule
  - Dates in a left column, tab to 1440 twips (2.54 cm), hanging indent
  - Bullets: 1 continuous sentence, 1.5-2 lines
  - One page, symmetric left/right margins

Nothing about fonts, sizes, italics or colour is configurable by design.
Only the vertical density (blank-line spacing) and the top/bottom margins flex,
and only to keep the CV on one page.

Schema: see cv_schema.json / SKILL.md.
"""

import argparse
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt, Twips, RGBColor

# ----------------------------------------------------------------------------
# Locked format constants (do not change - these mirror the LBS template)
# ----------------------------------------------------------------------------
FONT = "Arial"
BODY_PT = 10
NAME_PT = 11
BLACK = RGBColor(0, 0, 0)

TAB_TW = 1440          # date column width -> company/school starts here
BULLET_MARK_TW = 1440  # bullet glyph position
BULLET_TEXT_TW = 1620  # bullet text position

PAPER = {
    # width, height in twips
    "A4": (11906, 16838),
    "Letter": (12240, 15840),
}

# Margins in twips. LR is symmetric and fixed; TB flexes across density levels.
MARGIN_LR = 567        # 1.0 cm
DENSITY_LEVELS = [
    # (top, bottom, gap_pt_between_entries, gap_pt_between_sections)
    (737, 851, 6, 6),
    (737, 737, 4, 6),
    (624, 624, 3, 5),
    (567, 567, 2, 4),
    (454, 454, 0, 3),
    (454, 454, 0, 0),
]


# ----------------------------------------------------------------------------
# low-level helpers
# ----------------------------------------------------------------------------
def _style_run(run, bold=False, size=BODY_PT):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bool(bold)
    run.font.italic = False
    run.font.underline = False
    run.font.color.rgb = BLACK
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), FONT)


def _para(doc, *, left=0, hanging=0, space_before=0, space_after=0,
          align=None, tabs=(), keep_with_next=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Twips(left)
    if hanging:
        pf.first_line_indent = Twips(-hanging)
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.0
    pf.keep_with_next = keep_with_next
    pf.widow_control = False
    if align is not None:
        p.alignment = align
    for pos in tabs:
        p.paragraph_format.tab_stops.add_tab_stop(Twips(pos), WD_TAB_ALIGNMENT.LEFT)
    return p


def _add(p, text, bold=False, size=BODY_PT):
    if text == "":
        return None
    r = p.add_run(text)
    _style_run(r, bold=bold, size=size)
    return r


def _bottom_rule(p):
    ppr = p._element.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "auto")
    pbdr.append(bottom)
    ppr.append(pbdr)


def _bullet(doc, text, num_id, *, space_before=0):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Twips(BULLET_TEXT_TW)
    pf.first_line_indent = Twips(BULLET_MARK_TW - BULLET_TEXT_TW)
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(0)
    pf.line_spacing = 1.0
    pf.widow_control = False
    ppr = p._element.get_or_add_pPr()
    numpr = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl"); ilvl.set(qn("w:val"), "0")
    nid = OxmlElement("w:numId"); nid.set(qn("w:val"), str(num_id))
    numpr.append(ilvl); numpr.append(nid)
    ppr.insert(0, numpr)
    _add(p, text)
    return p


def _ensure_bullet_numbering(doc):
    """Create a single-level solid-bullet list definition, return its numId."""
    part = doc.part
    numbering_part = None
    for rel in part.rels.values():
        if "numbering" in rel.reltype:
            numbering_part = rel.target_part
            break
    if numbering_part is None:
        raise RuntimeError("template docx has no numbering part")
    root = numbering_part.element

    abstract_id = "900"
    num_id = 900

    ab = OxmlElement("w:abstractNum")
    ab.set(qn("w:abstractNumId"), abstract_id)
    mlt = OxmlElement("w:multiLevelType"); mlt.set(qn("w:val"), "hybridMultilevel")
    ab.append(mlt)
    lvl = OxmlElement("w:lvl"); lvl.set(qn("w:ilvl"), "0")
    for tag, val in (("w:start", "1"), ("w:numFmt", "bullet"), ("w:lvlText", ""),
                     ("w:lvlJc", "left")):
        e = OxmlElement(tag); e.set(qn("w:val"), val); lvl.append(e)
    ppr = OxmlElement("w:pPr")
    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), str(BULLET_TEXT_TW))
    ind.set(qn("w:hanging"), str(BULLET_TEXT_TW - BULLET_MARK_TW))
    ppr.append(ind); lvl.append(ppr)
    rpr = OxmlElement("w:rPr")
    rf = OxmlElement("w:rFonts")
    rf.set(qn("w:ascii"), "Symbol"); rf.set(qn("w:hAnsi"), "Symbol"); rf.set(qn("w:hint"), "default")
    rpr.append(rf); lvl.append(rpr)
    ab.append(lvl)

    n = OxmlElement("w:num"); n.set(qn("w:numId"), str(num_id))
    ai = OxmlElement("w:abstractNumId"); ai.set(qn("w:val"), abstract_id)
    n.append(ai)

    # abstractNum elements must precede num elements
    nums = root.findall(qn("w:num"))
    if nums:
        nums[0].addprevious(ab)
    else:
        root.append(ab)
    root.append(n)
    return num_id


def _set_page(doc, paper, top, bottom):
    s = doc.sections[0]
    w, h = PAPER[paper]
    s.page_width = Twips(w)
    s.page_height = Twips(h)
    s.top_margin = Twips(top)
    s.bottom_margin = Twips(bottom)
    s.left_margin = Twips(MARGIN_LR)
    s.right_margin = Twips(MARGIN_LR)   # symmetric, always
    s.header_distance = Twips(709)
    s.footer_distance = Twips(709)


# ----------------------------------------------------------------------------
# content helpers
# ----------------------------------------------------------------------------
def _dates(entry):
    s = str(entry.get("start", "") or "").strip()
    e = str(entry.get("end", "") or "").strip()
    if s and e:
        return s if s == e else f"{s} - {e}"
    return s or e


def _loc(*parts):
    return ", ".join([str(p).strip() for p in parts if p and str(p).strip()])


# ----------------------------------------------------------------------------
# main renderer
# ----------------------------------------------------------------------------
def render(data, paper, density):
    top, bottom, gap_entry, gap_section = DENSITY_LEVELS[density]

    doc = Document()
    # normalise the Normal style so nothing inherits Calibri/11pt/spacing
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.font.size = Pt(BODY_PT)
    st.font.color.rgb = BLACK
    st.paragraph_format.space_after = Pt(0)
    st.paragraph_format.space_before = Pt(0)
    st.paragraph_format.line_spacing = 1.0
    rpr = st.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), FONT)

    _set_page(doc, paper, top, bottom)
    num_id = _ensure_bullet_numbering(doc)

    # ---- header -------------------------------------------------------
    p = _para(doc, align=WD_ALIGN_PARAGRAPH.CENTER)
    _add(p, data["name"].strip(), bold=True, size=NAME_PT)

    contact_bits = [b for b in (
        data.get("email"), data.get("phone"), data.get("linkedin"), data.get("location")
    ) if b and str(b).strip()]
    if contact_bits:
        p = _para(doc, align=WD_ALIGN_PARAGRAPH.CENTER)
        _add(p, "   ".join(str(b).strip() for b in contact_bits), bold=True)

    def section(title):
        p = _para(doc, space_before=gap_section, keep_with_next=True)
        _add(p, title.upper(), bold=True)
        _bottom_rule(p)

    # ---- education ----------------------------------------------------
    edu = data.get("education") or []
    if edu:
        section("Education")
        for i, e in enumerate(edu):
            head = _para(doc, left=TAB_TW, hanging=TAB_TW,
                         space_before=gap_entry if i else 2,
                         tabs=(TAB_TW,), keep_with_next=True)
            _add(head, _dates(e), bold=True)
            _add(head, "\t", bold=True)
            _add(head, _loc(e.get("institution"), e.get("city"), e.get("country")), bold=True)
            for line in (e.get("lines") or []):
                if not str(line).strip():
                    continue
                sub = _para(doc, left=TAB_TW)
                _add(sub, str(line).strip())

    # ---- business experience ------------------------------------------
    exp = data.get("experience") or []
    if exp:
        section(data.get("experience_heading", "Business Experience"))
        for i, c in enumerate(exp):
            head = _para(doc, left=TAB_TW, hanging=TAB_TW,
                         space_before=gap_entry if i else 2,
                         tabs=(TAB_TW,), keep_with_next=True)
            _add(head, _dates(c), bold=True)
            _add(head, "\t", bold=True)
            _add(head, _loc(c.get("company"), c.get("city"), c.get("country")), bold=True)
            if c.get("descriptor"):
                d = _para(doc, left=TAB_TW, keep_with_next=True)
                _add(d, str(c["descriptor"]).strip(), bold=True)
            for j, role in enumerate(c.get("roles") or []):
                rp = _para(doc, left=TAB_TW, hanging=TAB_TW, tabs=(TAB_TW,),
                           space_before=(2 if j else 0), keep_with_next=True)
                rdates = _dates(role)
                if rdates:
                    _add(rp, rdates, bold=True)
                _add(rp, "\t", bold=True)
                title = str(role.get("title", "")).strip()
                if role.get("duration"):
                    title = f"{title} ({str(role['duration']).strip()})"
                _add(rp, title, bold=True)
                for b in (role.get("bullets") or []):
                    if str(b).strip():
                        _bullet(doc, str(b).strip(), num_id)

    # ---- additional information ---------------------------------------
    add = data.get("additional") or []
    if add:
        section("Additional Information")
        label_tw = int(data.get("additional_label_tab", TAB_TW))
        for i, item in enumerate(add):
            if isinstance(item, str):
                label, text = "", item
            else:
                label, text = item.get("label", ""), item.get("text", "")
            p = _para(doc, left=label_tw, hanging=label_tw, tabs=(label_tw,),
                      space_before=(2 if i else 2))
            if label:
                _add(p, str(label).strip(), bold=True)
            _add(p, "\t")
            _add(p, str(text).strip())

    return doc


# ----------------------------------------------------------------------------
# page fitting
# ----------------------------------------------------------------------------
def _soffice():
    for c in ("soffice", "libreoffice"):
        if shutil.which(c):
            return c
    return None


def page_count(docx_path):
    """Return page count via LibreOffice, or None if unavailable."""
    soffice = _soffice()
    if not soffice:
        return None
    with tempfile.TemporaryDirectory() as td:
        try:
            subprocess.run(
                [soffice, "--headless", "--norestore", "--convert-to", "pdf",
                 "--outdir", td, docx_path],
                check=True, capture_output=True, timeout=180,
                env={**os.environ, "HOME": td},
            )
        except Exception:
            return None
        pdfs = [f for f in os.listdir(td) if f.endswith(".pdf")]
        if not pdfs:
            return None
        raw = open(os.path.join(td, pdfs[0]), "rb").read()
        n = raw.count(b"/Type /Page") - raw.count(b"/Type /Pages")
        if n <= 0:
            n = len(re.findall(rb"/Type\s*/Page[^s]", raw))
        return max(n, 1)


def export_pdf(docx_path, out_pdf):
    soffice = _soffice()
    if not soffice:
        return False
    outdir = os.path.dirname(os.path.abspath(out_pdf)) or "."
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(
            [soffice, "--headless", "--norestore", "--convert-to", "pdf",
             "--outdir", outdir, docx_path],
            check=True, capture_output=True, timeout=180,
            env={**os.environ, "HOME": td},
        )
    produced = os.path.splitext(docx_path)[0] + ".pdf"
    if os.path.abspath(produced) != os.path.abspath(out_pdf) and os.path.exists(produced):
        shutil.move(produced, out_pdf)
    return os.path.exists(out_pdf)


def estimate_overflow(data, paper):
    """Crude fallback when LibreOffice is unavailable: line budget."""
    usable_tw = PAPER[paper][1] - 737 - 851
    lines_available = usable_tw / 230.0            # ~11.5pt per 10pt Arial line
    chars_per_line = 118 if paper == "A4" else 122
    lines = 2                                       # name + contact
    for sec in ("education", "experience"):
        if data.get(sec):
            lines += 1.6
    if data.get("additional"):
        lines += 1.6
    for e in data.get("education") or []:
        lines += 1 + len([l for l in (e.get("lines") or []) if str(l).strip()])
    for c in data.get("experience") or []:
        lines += 1 + (1 if c.get("descriptor") else 0)
        for r in c.get("roles") or []:
            lines += 1
            for b in r.get("bullets") or []:
                lines += max(1, -(-len(str(b)) // (chars_per_line - 12)))
    for a in data.get("additional") or []:
        t = a if isinstance(a, str) else f"{a.get('label','')} {a.get('text','')}"
        lines += max(1, -(-len(t) // (chars_per_line - 12)))
    return lines, lines_available


def build(data, out_path, paper="A4", autofit=True, verbose=True):
    tried = []
    max_density = len(DENSITY_LEVELS) - 1 if autofit else 0
    for density in range(max_density + 1):
        doc = render(copy.deepcopy(data), paper, density)
        doc.save(out_path)
        n = page_count(out_path)
        tried.append((density, n))
        if n is None:
            lines, avail = estimate_overflow(data, paper)
            if verbose:
                print(f"[warn] LibreOffice not available; page count not verified.")
                print(f"[info] estimated {lines:.0f} lines vs ~{avail:.0f} available.")
            return {"pages": None, "density": density,
                    "estimated_lines": lines, "line_budget": avail}
        if n == 1:
            if verbose:
                print(f"[ok] one page at density level {density} "
                      f"(margins T/B {DENSITY_LEVELS[density][0]}/{DENSITY_LEVELS[density][1]} tw, "
                      f"L/R {MARGIN_LR} tw symmetric).")
            return {"pages": 1, "density": density}
        if verbose:
            print(f"[..] density {density} -> {n} pages, tightening.")
    return {"pages": tried[-1][1], "density": max_density, "overflow": True}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--paper", choices=list(PAPER), default="A4")
    ap.add_argument("--no-autofit", action="store_true")
    ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args()

    with open(a.input, encoding="utf-8") as f:
        data = json.load(f)
    if data.get("paper") and not any(x.startswith("--paper") for x in sys.argv):
        a.paper = data["paper"]

    res = build(data, a.output, paper=a.paper, autofit=not a.no_autofit)
    if res.get("overflow"):
        print(f"[FAIL] still {res['pages']} pages at maximum density.")
        print("       Cut content: drop the weakest bullet, shorten the longest bullets, "
              "or trim Additional Information. Do NOT change fonts or sizes.")
        sys.exit(2)
    if a.pdf:
        pdf = os.path.splitext(a.output)[0] + ".pdf"
        if export_pdf(a.output, pdf):
            print(f"[ok] pdf -> {pdf}")
    print(f"[ok] wrote {a.output}")


if __name__ == "__main__":
    main()
