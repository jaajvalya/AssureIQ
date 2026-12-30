#!/usr/bin/env python3
"""Build a single 16:9 GRCHive overview slide as PowerPoint."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import nsmap, qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "GRCHive-overview.pptx"
LOGO = ROOT / "grchive-logo.png"

NAVY = RGBColor(0x1E, 0x3A, 0x8A)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
INK = RGBColor(0x0F, 0x17, 0x2A)
MUTED = RGBColor(0x47, 0x55, 0x69)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PAGE = RGBColor(0xF4, 0xF7, 0xFB)
LINE = RGBColor(0xE2, 0xE8, 0xF0)
SOFT = RGBColor(0xEF, 0xF6, 0xFF)
PALE = RGBColor(0xDB, 0xEA, 0xFE)
ROW = RGBColor(0xF8, 0xFA, 0xFC)


def set_run(run, text, size, color, bold=False, font="Calibri"):
    run.text = text
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.name = font


def add_text_box(slide, l, t, w, h, text, size, color, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = Emu(0)
    tf.margin_right = Emu(0)
    tf.margin_top = Emu(0)
    tf.margin_bottom = Emu(0)
    try:
        tf._txBody.bodyPr.set("anchor", {MSO_ANCHOR.TOP: "t", MSO_ANCHOR.MIDDLE: "ctr", MSO_ANCHOR.BOTTOM: "b"}[anchor])
    except Exception:
        pass
    p = tf.paragraphs[0]
    p.alignment = align
    set_run(p.add_run() if p.runs else p.add_run(), text, size, color, bold)
    # first paragraph already has an empty run in some versions; keep simple:
    if not p.runs:
        run = p.add_run()
        set_run(run, text, size, color, bold)
    else:
        # python-pptx creates a run when assigning p.text; we used add_run on empty.
        pass
    return box


def fill_shape(shape, color):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def panel(slide, l, t, w, h):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    shape.adjustments[0] = 0.06
    shape.fill.solid()
    shape.fill.fore_color.rgb = WHITE
    shape.line.color.rgb = LINE
    shape.line.width = Pt(1)
    return shape


def section_title(slide, l, t, number, title):
    circ = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(l), Inches(t), Inches(0.28), Inches(0.28))
    fill_shape(circ, NAVY)
    tf = circ.text_frame
    tf.word_wrap = False
    tf.margin_left = Emu(0)
    tf.margin_right = Emu(0)
    tf.margin_top = Emu(0)
    tf.margin_bottom = Emu(0)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    set_run(run, str(number), 11, WHITE, True)
    add_textbox(slide, l + 0.34, t - 0.02, 5.6, 0.32, title, 15, NAVY, True)


def add_textbox(slide, l, t, w, h, text, size, color, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Emu(0)
    tf.margin_right = Emu(0)
    tf.margin_top = Emu(0)
    tf.margin_bottom = Emu(0)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    set_run(run, text, size, color, bold)
    return box


def add_bullets(slide, l, t, w, h, items, size=11):
    box = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Emu(0)
    tf.margin_right = Emu(0)
    tf.margin_top = Emu(0)
    tf.margin_bottom = Emu(0)
    for i, (lead, rest) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.level = 0
        p.space_after = Pt(5)
        p.line_spacing = 1.05
        r1 = p.add_run()
        set_run(r1, "• " + lead, size, NAVY, True)
        r2 = p.add_run()
        set_run(r2, rest, size, INK, False)
    return box


def set_cell(cell, text, size, color, bold=False, fill=None, align=PP_ALIGN.LEFT):
    cell.text = ""
    if fill is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
    else:
        cell.fill.background()
    tf = cell.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.06)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    set_run(run, text, size, color, bold)
    # borders
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        ln = etree.SubElement(tcPr, qn(f"a:{edge}"))
        ln.set("w", "6350")
        sf = etree.SubElement(ln, qn("a:solidFill"))
        srgb = etree.SubElement(sf, qn("a:srgbClr"))
        srgb.set("val", "E2E8F0")


def add_table(slide, l, t, w, h, rows):
    table_shape = slide.shapes.add_table(len(rows), 3, Inches(l), Inches(t), Inches(w), Inches(h))
    table = table_shape.table
    table.columns[0].width = Inches(1.35)
    table.columns[1].width = Inches(3.15)
    table.columns[2].width = Inches(w - 4.50)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            if r == 0:
                set_cell(table.cell(r, c), value, 8, NAVY, True, SOFT)
            elif r == len(rows) - 1:
                set_cell(table.cell(r, c), value, 8, INK, True, ROW)
            else:
                set_cell(table.cell(r, c), value, 8, INK, False, WHITE)
        table.rows[r].height = Inches(0.34 if r else 0.28)
    return table_shape


def add_mod(slide, l, t, w, h, title, subtitle):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    shape.adjustments[0] = 0.12
    shape.fill.solid()
    shape.fill.fore_color.rgb = SOFT
    shape.line.color.rgb = RGBColor(0xBF, 0xDB, 0xFE)
    shape.line.width = Pt(1)
    add_textbox(slide, l + 0.08, t + 0.06, w - 0.12, 0.22, title, 11, NAVY, True)
    add_textbox(slide, l + 0.08, t + 0.28, w - 0.12, 0.42, subtitle, 9, MUTED, False)


def add_feature_block(slide, l, t, w, h, title, lines):
    add_textbox(slide, l, t, w, 0.22, title, 12, NAVY, True)
    box = slide.shapes.add_textbox(Inches(l), Inches(t + 0.22), Inches(w), Inches(h - 0.22))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Emu(0)
    tf.margin_right = Emu(0)
    tf.margin_top = Emu(0)
    tf.margin_bottom = Emu(0)
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(2)
        run = p.add_run()
        set_run(run, "• " + line, 11, INK, False)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    # background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    fill_shape(bg, PAGE)

    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.92))
    fill_shape(header, NAVY)
    slide.shapes.add_picture(str(LOGO), Inches(0.28), Inches(0.14), height=Inches(0.64))
    add_textbox(slide, 7.1, 0.18, 5.9, 0.34, "Enterprise Data & AI GRC platform", 20, WHITE, True, PP_ALIGN.RIGHT)
    add_textbox(
        slide,
        6.4,
        0.52,
        6.6,
        0.28,
        "One inventory  ·  one control library  ·  one evidence store  ·  one audit trail",
        12,
        PALE,
        False,
        PP_ALIGN.RIGHT,
    )

    # panels
    panel(slide, 0.18, 1.04, 6.38, 3.02)
    panel(slide, 6.70, 1.04, 6.45, 3.02)
    panel(slide, 0.18, 4.18, 6.38, 2.92)
    panel(slide, 6.70, 4.18, 6.45, 2.92)

    section_title(slide, 0.34, 1.14, 1, "Business impact")
    add_bullets(
        slide,
        0.36,
        1.50,
        6.05,
        2.45,
        [
            ("One operating picture of the EDP. ", "Leaders see obligation status, control health, risk and audit findings without stitching catalogues, GRC tools and spreadsheets."),
            ("Test once, comply many. ", "A control and its evidence count across mapped laws, standards and internal policies."),
            ("Proof ready before anyone asks. ", "Hashed evidence, expiry checks and a downloadable audit pack support Internal Audit, customers and regulators."),
            ("Safer data and AI use. ", "Policy-as-code gates record purpose, quality, DLP and RAG checks before sensitive use is approved."),
            ("Fewer false greens. ", "Three Lines independence keeps Internal Audit read-only, so teams cannot close their own findings."),
            ("Connected decisions. ", "Ownership, risk, obligations, incidents and findings stay linked, so a failed control can change posture."),
        ],
        size=11,
    )

    section_title(slide, 6.86, 1.14, 2, "Market comparison and target customers")
    add_table(
        slide,
        6.86,
        1.48,
        6.14,
        2.12,
        [
            ["Tool", "Primary strength", "Typical target customers"],
            ["Collibra", "Catalogue, lineage, stewardship, AI Command Center", "Large regulated enterprises; CDO; FS, healthcare, manufacturing"],
            ["OneTrust", "Privacy, DPIA, consent, TPRM, AI governance", "Privacy / legal / compliance; multi-jurisdiction enterprises"],
            ["ServiceNow IRM", "Enterprise GRC workflow, CMDB, IT + risk", "CIO / CISO organisations already on ServiceNow"],
            ["Credo AI", "AI & agent registry, EU AI Act / NIST / ISO 42001", "Enterprise AI governance; FS, insurance, healthcare, federal"],
            ["GRCHive", "Unified data + AI GRC: EDP controls, CCM, evidence, audit", "EDP + AI enterprises; CDO, CCO, CISO, CRO, CAE, DPO"],
        ],
    )
    add_textbox(slide, 6.86, 3.64, 6.1, 0.18, "Target industries: manufacturing, financial services, healthcare, insurance, life sciences, public sector.", 9, MUTED, False)
    add_textbox(slide, 6.86, 3.82, 6.1, 0.18, "Best-fit buyers: CDO / data platform owner, CCO, CISO, CRO, CAE / Internal Audit, DPO.", 9, INK, False)

    section_title(slide, 0.34, 4.28, 3, "Solution overview")
    mods = [
        ("Governance", "Ownership, councils, EDP areas A01–A10"),
        ("Compliance", "Obligations, controls, measures, evidence"),
        ("Risk", "Register, waivers, incidents, remediation"),
        ("Audit", "Findings, heatmap, reports, hash-chained trail"),
        ("Privacy", "Obligations, processing, breach handling"),
    ]
    x = 0.34
    for title, sub in mods:
        add_mod(slide, x, 4.64, 1.20, 0.78, title, sub)
        x += 1.24
    add_textbox(slide, 0.36, 5.50, 6.02, 0.22, "How it works", 11, NAVY, True)
    add_textbox(
        slide,
        0.36,
        5.72,
        6.02,
        1.22,
        "GRCHive is the operating system for enterprise data-platform compliance. Work follows one chain: obligation → control → measure → evidence → adherence. An obligation is met only when its controls work and current evidence proves it. Governance, Risk, Compliance and Audit share the same records. Shared core: connectors, IAM, OpenAPI 3.1, evidence, continuous monitoring and Three Lines roles. Aligned to ISO 37301, ISO/IEC 27001, ISO/IEC 42001, NIST AI RMF, EU AI Act, GDPR/CCPA and IIA Three Lines.",
        11,
        INK,
        False,
    )

    section_title(slide, 6.86, 4.28, 4, "Features")
    add_feature_block(
        slide, 6.86, 4.62, 3.05, 1.18, "Governance",
        ["Executive posture home", "Governance controls, councils, charters", "Domain stewardship and EDP areas A01–A10", "Global search across GRC records"],
    )
    add_feature_block(
        slide, 10.00, 4.62, 2.95, 1.18, "Compliance",
        ["Obligations register with CSV import", "Controls mapping and coverage gaps", "Policy-as-code, CCM measures, config", "External, internal and assurance categories"],
    )
    add_feature_block(
        slide, 6.86, 5.84, 3.05, 1.16, "Risk and privacy operations",
        ["Risk register and treatments", "Exceptions and time-bound waivers", "Incidents and personal-data breaches", "Issues and remediation"],
    )
    add_feature_block(
        slide, 10.00, 5.84, 2.95, 1.16, "Audit and platform",
        ["Findings, heatmap, executive/tech reports", "Evidence, maturity, immutable audit trail", "Audit Pack ZIP and integrity check", "Connectors, IAM, logs, OpenAPI 3.1"],
    )

    add_textbox(slide, 0.22, 7.18, 6.4, 0.24, "GRCHive  ·  ACL Digital, an ALTEN group company", 10, MUTED, False)
    add_textbox(
        slide,
        6.4,
        7.18,
        6.7,
        0.24,
        "Competitor rows summarise published product positioning.",
        10,
        MUTED,
        False,
        PP_ALIGN.RIGHT,
    )

    prs.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
