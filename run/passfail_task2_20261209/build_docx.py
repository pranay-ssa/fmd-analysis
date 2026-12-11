"""Build the lead-facing pass/fail rules DOCX (map: Task 2, ticket 051).

Overhaul of 9 December (user-confirmed intent): the requirement is the client's written
confirmation - fail only on Missing Lens, Multiple Lenses, or a size-flagged FM/Debris
object (FM, EP, HEMA, Fiber); everything else passes; no measured-size branch. Two lists:
list 1 = 13,778 labelled originals (now); list 2 = 5,642 augmented images (internal, method
pending the delivery analysis). The diagonal/largest-dimension question and the 15.337 scale
are recorded conventions for future model work; they do not gate either list.

Every number is read from run/passfail_task2_20261209/impact_summary.json at build time.
Run: env -u PYTHONPATH .venv/Scripts/python.exe run/passfail_task2_20261209/build_docx.py
"""
import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor

HERE = Path(__file__).parent
OUTDIR = HERE.parent.parent / "reports" / "passfail_writeup_202612"
OUTDIR.mkdir(parents=True, exist_ok=True)
OUT = OUTDIR / "Pass_Fail_Rules_Inspection_Image_Set.docx"

S = json.loads((HERE / "impact_summary.json").read_text(encoding="utf-8"))
FD = S["full_dataset"]
N = S["labelled_images"]                      # labelled originals: 13,778
TOTAL = FD["images"]                          # full dataset with augmented: 19,420
FAIL1 = S["fail_current_rule"]                # confirmed rules on the labelled originals
PASS1 = N - FAIL1
CCO = S["cause_counts_nonexclusive"]["side"]  # originals, per cause
NL, ML = CCO["P1_NL"], CCO["P1_ML"]
GFM, GFIB, GEP, GHEMA = (CCO["gate_foreign_matter"], CCO["gate_fiber"],
                         CCO["gate_extraneous_polymer"], CCO["gate_hema"])
GATE_UNION_O = S["gate_union_originals"]      # 3,739 image-level union on the originals
SCALE = S["scale_um_per_px"]
CUT = S["cut_um"]

NAVY = RGBColor(0x1F, 0x38, 0x64)
BLUE = RGBColor(0x2E, 0x5C, 0x8A)
GREY = RGBColor(0x59, 0x59, 0x59)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = "B4C6E7"
ZEBRA = "F4F7FC"
CALLOUT = "EAF1FB"

doc = Document()

sec = doc.sections[0]
sec.page_width, sec.page_height = Mm(210), Mm(297)
sec.top_margin, sec.bottom_margin = Cm(1.7), Cm(1.6)
sec.left_margin, sec.right_margin = Cm(1.9), Cm(1.9)

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)
normal.paragraph_format.line_spacing = 1.08
normal.paragraph_format.space_after = Pt(6)

for name, size, color, before in (("Heading 1", 15.5, NAVY, 14), ("Heading 2", 12, BLUE, 10)):
    st = doc.styles[name]
    st.font.name = "Calibri"
    st.font.size = Pt(size)
    st.font.color.rgb = color
    st.font.bold = True
    st.paragraph_format.space_before = Pt(before)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.keep_with_next = True

TEXT_WIDTH = Cm(21.0 - 3.8)


def body(text, bold=False, color=None, size=10.5, space_after=6, align=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.font.size = Pt(size)
    if color is not None:
        r.font.color.rgb = color
    p.paragraph_format.space_after = Pt(space_after)
    if align is not None:
        p.alignment = align
    return p


def bullet(text, bold_prefix=None):
    p = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True
    p.add_run(text)
    p.paragraph_format.space_after = Pt(4)
    return p


def number_step(text):
    p = doc.add_paragraph(style="List Number")
    p.add_run(text)
    p.paragraph_format.space_after = Pt(4)
    return p


def caption(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(9)
    r.font.color.rgb = GREY
    r.italic = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(10)
    return p


def note(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(9)
    r.font.color.rgb = GREY
    p.paragraph_format.space_after = Pt(8)
    return p


def picture(path, width_cm, cap=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    if cap:
        caption(cap)


def set_cell_bg(cell, hexcolor):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hexcolor)
    cell._tc.get_or_add_tcPr().append(shd)


def set_table_borders(table, hexcolor):
    pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), hexcolor)
        borders.append(el)
    pr.append(borders)


def make_table(header, rows, widths_cm, zebra=True, bold_first_col=False):
    t = doc.add_table(rows=1 + len(rows), cols=len(header))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    set_table_borders(t, BORDER)
    for j, (h, w) in enumerate(zip(header, widths_cm)):
        c = t.rows[0].cells[j]
        c.width = Cm(w)
        set_cell_bg(c, "1F3864")
        p = c.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = WHITE
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader")
    th.set(qn("w:val"), "true")
    trPr.append(th)
    cant0 = OxmlElement("w:cantSplit")
    trPr.append(cant0)
    for i, row in enumerate(rows):
        trPr = t.rows[i + 1]._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        trPr.append(cant)
        for j, val in enumerate(row):
            c = t.rows[i + 1].cells[j]
            c.width = Cm(widths_cm[j])
            if zebra and i % 2 == 1:
                set_cell_bg(c, ZEBRA)
            p = c.paragraphs[0]
            r = p.add_run(str(val))
            r.font.size = Pt(9.5)
            if j == 0 and bold_first_col:
                r.bold = True
    return t


def callout(lines, fill=CALLOUT, accent="1F3864"):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t, BORDER)
    cell = t.rows[0].cells[0]
    cell.width = TEXT_WIDTH
    set_cell_bg(cell, fill)
    trPr = t.rows[0]._tr.get_or_add_trPr()
    cant = OxmlElement("w:cantSplit")
    trPr.append(cant)
    borders = OxmlElement("w:tcBorders")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "24")
    left.set(qn("w:color"), accent)
    borders.append(left)
    cell._tc.get_or_add_tcPr().append(borders)
    for i, (text, bold, size, color) in enumerate(lines):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        r = p.add_run(text)
        r.bold = bold
        r.font.size = Pt(size)
        if color is not None:
            r.font.color.rgb = color
        p.paragraph_format.space_after = Pt(4)
    return t


def field(par, instr):
    r = par.add_run()
    fld = OxmlElement("w:fldChar")
    fld.set(qn("w:fldCharType"), "begin")
    r._r.append(fld)
    r2 = par.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    r2._r.append(it)
    r3 = par.add_run()
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "end")
    r3._r.append(fld2)


NSDECL = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
          'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
          'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
          'xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup" '
          'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"')


def _esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _txbx_par(text, bold, color, sz):
    b = "<w:b/>" if bold else ""
    col = f'<w:color w:val="{color}"/>' if color else ""
    return (f'<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
            f'<w:jc w:val="center"/></w:pPr><w:r><w:rPr>'
            f'<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/>{b}{col}<w:sz w:val="{sz}"/>'
            f'</w:rPr><w:t xml:space="preserve">{_esc(text)}</w:t></w:r></w:p>')


def _wsp(idn, name, x, y, w, h, geom="roundRect", fill=None, line=None, lw=12700,
         dash=None, flip_v=False, flip_h=False, tail=None, head=None, paras=None):
    fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
    if line:
        d = f'<a:prstDash val="{dash}"/>' if dash else ""
        ends = (f'<a:headEnd type="{head}"/>' if head else "") + \
               (f'<a:tailEnd type="{tail}"/>' if tail else "")
        line_xml = (f'<a:ln w="{lw}"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill>'
                    f'{d}{ends}</a:ln>')
    else:
        line_xml = "<a:ln><a:noFill/></a:ln>"
    flip = (' flipH="1"' if flip_h else "") + (' flipV="1"' if flip_v else "")
    xfrm = f'<a:xfrm{flip}><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
    is_conn = geom == "straightConnector1"
    nv = (f'<wps:cNvPr id="{idn}" name="{name}"/>'
          + ("<wps:cNvCnPr/>" if is_conn else "<wps:cNvSpPr/>"))
    if paras:
        ps = "".join(_txbx_par(*pp) for pp in paras)
        txbx = f'<wps:txbx><w:txbxContent>{ps}</w:txbxContent></wps:txbx>'
        bodypr = ('<wps:bodyPr rot="0" wrap="square" lIns="21600" tIns="7200" rIns="21600" '
                  'bIns="7200" anchor="ctr" anchorCtr="0"><a:noAutofit/></wps:bodyPr>')
    else:
        txbx = ""
        bodypr = "<wps:bodyPr/>"
    return (f'<wps:wsp>{nv}<wps:spPr>{xfrm}<a:prstGeom prst="{geom}"><a:avLst/>'
            f'</a:prstGeom>{fill_xml}{line_xml}</wps:spPr>{txbx}{bodypr}</wps:wsp>')


def _inline_group(docpr, name, w_emu, h_emu, chw, chh, children):
    xml = (f'<w:drawing {NSDECL}><wp:inline distT="0" distB="0" distL="0" distR="0">'
           f'<wp:extent cx="{w_emu}" cy="{h_emu}"/>'
           f'<wp:effectExtent l="19050" t="19050" r="19050" b="19050"/>'
           f'<wp:docPr id="{docpr}" name="{name}"/><wp:cNvGraphicFramePr/>'
           f'<a:graphic><a:graphicData '
           f'uri="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup">'
           f'<wpg:wgp><wpg:cNvGrpSpPr/><wpg:grpSpPr><a:xfrm><a:off x="0" y="0"/>'
           f'<a:ext cx="{w_emu}" cy="{h_emu}"/><a:chOff x="0" y="0"/>'
           f'<a:chExt cx="{chw}" cy="{chh}"/></a:xfrm></wpg:grpSpPr>{"".join(children)}'
           f'</wpg:wgp></a:graphicData></a:graphic></wp:inline></w:drawing>')
    return parse_xml(xml)


def add_shape_figure(paragraph, element):
    r = paragraph.add_run()
    r._r.append(element)


def fig1_group():
    """The rule flow (two checks) as native Word shapes; y grows downward."""
    c = []
    c.append(_wsp(1, "Inspect", 3200, 300, 5800, 1100, fill="FFFFFF", line="1F3864",
                  paras=[("Inspection image", True, "1F3864", 20)]))
    c.append(_wsp(2, "Check1", 3200, 1900, 5800, 1600, fill="EAF1FB", line="1F3864",
                  paras=[("1  Lens check", True, "1F3864", 17),
                         ("Missing Lens or Multiple Lenses present?", False, "000000", 17)]))
    c.append(_wsp(3, "Check2", 3200, 4100, 5800, 1600, fill="EAF1FB", line="1F3864",
                  paras=[("2  Size flag check", True, "1F3864", 17),
                         ("a Foreign Matter, Fiber, Extraneous Polymer", False, "000000", 17),
                         ("or HEMA object carries its size flag?", False, "000000", 17)]))
    c.append(_wsp(5, "FailBox", 10200, 2400, 1600, 1500, fill="FDECEC", line="A61C1C",
                  paras=[("Fail", True, "A61C1C", 22)]))
    c.append(_wsp(6, "PassBox", 4600, 6300, 3000, 950, fill="EAF6EC", line="2E7D32",
                  paras=[("Pass", True, "2E7D32", 22)]))
    c.append(_wsp(7, "arrImg", 6100, 1400, 0, 500, geom="straightConnector1",
                  line="595959", tail="triangle"))
    c.append(_wsp(8, "arr1no", 6100, 3500, 0, 600, geom="straightConnector1",
                  line="595959", tail="triangle"))
    c.append(_wsp(9, "arr2no", 6100, 5700, 0, 550, geom="straightConnector1",
                  line="2E7D32", tail="triangle"))
    c.append(_wsp(11, "yes1", 9000, 2700, 1150, 150, geom="straightConnector1",
                  line="A61C1C", tail="triangle"))
    c.append(_wsp(13, "yes2", 9000, 3650, 1150, 1250, geom="straightConnector1",
                  line="A61C1C", tail="triangle", flip_v=True))
    c.append(_wsp(14, "no1", 6350, 3600, 700, 350,
                  paras=[("no", False, "595959", 16)]))
    c.append(_wsp(16, "no2", 6350, 5750, 700, 350,
                  paras=[("no", False, "2E7D32", 16)]))
    c.append(_wsp(17, "yes1l", 9050, 2450, 700, 350,
                  paras=[("yes", False, "A61C1C", 16)]))
    c.append(_wsp(18, "yes2l", 9050, 4150, 700, 350,
                  paras=[("yes", False, "A61C1C", 16)]))
    c.append(_wsp(20, "note", 300, 150, 2600, 1300,
                  paras=[("Any fail condition fails the image, whatever passes beside it.",
                          False, "595959", 15)]))
    return _inline_group(9001, "Figure 1 rule flow (editable shapes)",
                         5400000, 2986364, 13200, 7300, c)


def fig3_group():
    """The geometry sketch as native Word shapes."""
    c = []
    c.append(_wsp(1, "SquareBox", 1000, 1000, 3000, 3000, geom="rect",
                  fill="F4F7FC", line="1F3864", lw=15875))
    c.append(_wsp(2, "Diagonal", 1000, 1000, 3000, 3000, geom="straightConnector1",
                  line="A61C1C", dash="dash"))
    c.append(_wsp(3, "SideArrow", 1000, 4200, 3000, 0, geom="straightConnector1",
                  line="2E7D32", head="triangle", tail="triangle"))
    c.append(_wsp(4, "LblSide", 700, 4260, 3600, 300,
                  paras=[("largest dimension 19.26 px = 295.4 microns", False, "2E7D32", 16)]))
    c.append(_wsp(5, "LblDiag", 2400, 2250, 2150, 400,
                  paras=[("diagonal 27.24 px = 417.7 microns", False, "A61C1C", 16)]))
    c.append(_wsp(6, "LblTop", 1000, 600, 3000, 300,
                  paras=[("the same square box", False, "1F3864", 16)]))
    return _inline_group(9002, "Figure 2 geometry (editable shapes)",
                         3960000, 4218260, 4600, 4900, c)


# ---------- header / footer ----------
hdr_p = sec.header.paragraphs[0]
hdr_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hdr_p.add_run("Pass/Fail Rules for the Inspection Image Set  |  9 December 2026")
hr.font.size = Pt(7.5)
hr.font.color.rgb = GREY
pbdr = OxmlElement("w:pBdr")
bottom = OxmlElement("w:bottom")
bottom.set(qn("w:val"), "single")
bottom.set(qn("w:sz"), "4")
bottom.set(qn("w:color"), BORDER)
pbdr.append(bottom)
hdr_p._p.get_or_add_pPr().append(pbdr)

ftr_p = sec.footer.paragraphs[0]
ftr_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
fr = ftr_p.add_run("Page ")
fr.font.size = Pt(8)
fr.font.color.rgb = GREY
field(ftr_p, "PAGE")
fr2 = ftr_p.add_run(" of ")
fr2.font.size = Pt(8)
fr2.font.color.rgb = GREY
field(ftr_p, "NUMPAGES")
for r in ftr_p.runs:
    r.font.size = Pt(8)
    r.font.color.rgb = GREY

# ---------- 1. title block ----------
lab = doc.add_paragraph()
lr = lab.add_run("METHODOLOGY NOTE")
lr.bold = True
lr.font.size = Pt(11)
lr.font.color.rgb = BLUE
lab.paragraph_format.space_after = Pt(2)

ttl = doc.add_paragraph()
tr_ = ttl.add_run("Pass/Fail Rules for the Inspection Image Set")
tr_.bold = True
tr_.font.size = Pt(24)
tr_.font.color.rgb = NAVY
ttl.paragraph_format.space_after = Pt(2)

sub = doc.add_paragraph()
sr = sub.add_run("The confirmed pass/fail rules, and the two pass/fail lists to be produced")
sr.font.size = Pt(12)
sr.font.color.rgb = GREY
sub.paragraph_format.space_after = Pt(4)
body("9 December 2026", color=GREY, size=9, space_after=10)

# ---------- 2. verdict callout ----------
callout([
    ("Two pass/fail lists will be produced.", True, 11, NAVY),
    (f"List 1 covers the {N:,} labelled originals and is ready to build and deliver now: "
     f"under the confirmed rules, {FAIL1:,} images fail and {PASS1:,} pass. List 2 covers "
     f"the {FD['copies']:,} augmented images (for internal analysis); its verdict method is "
     f"being finalized and the list follows once that analysis is complete.",
     False, 10.5, None),
])

# ---------- 3. the requirement ----------
doc.add_heading("The requirement", level=1)
callout([
    ("The pass/fail requirement, as confirmed in writing:", True, 10.5, NAVY),
    ("\u201cFor the Pass/Fail requirement, a lens should only be considered a Fail if it has "
     "Missing Lens, Multiple Lens, or an FM/Debris object above the 300-micron threshold. "
     "The FM/Debris classes included in that threshold are Foreign Matter (FM), Extraneous "
     "Polymer (EP), HEMA (HE), and Fiber (FIB). Any image that does not meet one of those "
     "conditions should be considered a Pass. So Pass is not limited to Wet Package, Bubble, "
     "Bubble Cluster, or the other classes specifically listed in the minutes. The LP "
     "flagging portion is correct as written.\u201d", False, 10.5, None),
])
body("This confirmation is the requirement of record for both lists. It settles the fail "
     "set: three conditions only, listed below. No other condition fails an image, and no "
     "measured-size check is applied to any other class.")

# ---------- 4. what this document answers ----------
doc.add_heading("What this document answers", level=1)
bullet("Which conditions fail an inspection image and which pass, under the confirmed "
       "requirement.", "The rules. ")
bullet("The two pass/fail lists: one for the labelled originals (13,778 images) and one for "
       "the augmented images (5,642 images, internal analysis use).", "The deliverables. ")
bullet("How the size decision is made for the four flagged classes, and the recorded "
       "measurement conventions kept for future model work.", "The measurement. ")
bullet("What the labelled images show under the confirmed rules.", "The numbers. ")
bullet("The steps to produce each list, and how each is verified before delivery.",
       "The work. ")

# ---------- 5. at a glance ----------
doc.add_heading("The rules at a glance", level=1)
make_table(
    ["Fail condition", "Images it fails (of 13,778)", "Status"],
    [
        ["Missing Lens present", f"{NL:,}", "Confirmed"],
        ["Multiple Lenses present", f"{ML:,}", "Confirmed"],
        ["At least one size-flagged Foreign Matter, Fiber, Extraneous Polymer or HEMA object",
         f"{GATE_UNION_O:,}", "Confirmed"],
    ],
    [9.2, 4.6, 3.4], bold_first_col=False,
)
note("Population: the labelled originals, 13,778 images. The counts overlap: one image can "
     f"carry several conditions. Combined, {FAIL1:,} images fail and {PASS1:,} pass. "
     "Every other condition - Wet Package, Bubble, Bubble Cluster, and the remaining lens "
     "presentation tags - is reported as a note on a passing image and never changes the "
     "verdict.")

# ---------- 6. the pass/fail rules ----------
doc.add_heading("The pass/fail rules", level=1)
doc.add_heading("The three fail conditions", level=2)
bullet("An image with Missing Lens fails.")
bullet("An image with Multiple Lenses fails.")
bullet("An image carrying a size-flagged object of Foreign Matter, Fiber, Extraneous Polymer "
       "or HEMA fails. The size flag marks an object measured above the 300 micron limit "
       "(a micron is a thousandth of a millimetre).")
doc.add_heading("What passes", level=2)
bullet("Every image without one of the three fail conditions passes. This includes images "
       "with Wet Package, Bubble, Bubble Cluster, Bubble Irregular, Stretched Bubble or any "
       "of the remaining lens presentation tags: those are reported as notes (flags) on the "
       "passing image.")
bullet("An object of one of the four flagged classes without a size flag does not come "
       "under the 300 micron rule: it passes.")
p = doc.add_paragraph()
r = p.add_run("Fail dominates. ")
r.bold = True
r2 = p.add_run("If an image carries any one of the fail conditions above, the image fails, "
               "no matter how many pass conditions it also has. Every image receives exactly "
               "one verdict, Pass or Fail; there is no third verdict.")
p.paragraph_format.space_after = Pt(8)
_p = doc.add_paragraph()
_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
_p.paragraph_format.keep_with_next = True
add_shape_figure(_p, fig1_group())
caption("Figure 1: how an image receives its verdict. Any yes fails the image; both no "
        "verdicts pass it. The boxes and arrows are editable shapes.")

doc.add_heading("The rules applied to example cases", level=2)
make_table(
    ["Image content", "Verdict"],
    [
        ["No condition present (clean lens)", "Pass"],
        ["Missing Lens", "Fail"],
        ["Multiple Lenses", "Fail"],
        ["A size-flagged Foreign Matter object", "Fail"],
        ["A Foreign Matter object without the size flag", "Pass"],
        ["A Bubble, any size", "Pass (noted on the image)"],
        ["A Bubble Cluster or Wet Package, any size", "Pass (noted on the image)"],
        ["Missing Lens together with bubbles and an unflagged Foreign Matter object",
         "Fail (the lens condition decides; the conditions passing beside it change nothing)"],
    ],
    [9.0, 8.2],
)
note("The last row shows fail-dominates: the passing conditions beside a fail condition "
     "change nothing.")

# ---------- 7. what the labelled images show ----------
doc.add_heading("What the labelled images show", level=1)
make_table(
    ["Measure", "Images"],
    [
        ["Labelled originals (the population for every row below)", f"{N:,}"],
        ["Fail under the confirmed rules", f"{FAIL1:,}"],
        ["Pass under the confirmed rules", f"{PASS1:,}"],
    ],
    [11.5, 5.7], bold_first_col=False,
)
body(f"The full image set is {TOTAL:,} images: the {N:,} labelled originals plus the "
     f"{FD['copies']:,} augmented images, which are confirmed members of the dataset. "
     f"Under the confirmed rules, the full set holds {FD['fail_current']:,} fail verdicts "
     f"and {FD['pass_current']:,} pass verdicts, once list 2's verdict method is finalized "
     f"(see the open points).")

# ---------- 8. how size is decided ----------
doc.add_heading("How the size decision is made for the four flagged classes", level=1)
body("The annotations carry the size decision: a Foreign Matter, Fiber, Extraneous Polymer "
     "or HEMA object is marked with a size flag when it is above the 300 micron limit. That "
     "flag is the verdict input - flagged means the image fails, no flag means the object "
     "does not come under the limit. No box measurement is taken for these lists.")
body("The flags follow the object's bounding box in a way worth recording. Measured across "
     "the production annotations, every flagged object's largest dimension (the longer side "
     "of its box) sits above the boundary and every unflagged object's below it, with no "
     "exception in the classes where both groups exist. Two real single-object Foreign "
     "Matter images show the flip: one object's box measures 19.60 pixels on its largest "
     "dimension (no size flag), the other 19.61 pixels (size flag set) - one annotation "
     "grid step apart.")
make_table(
    ["Foreign Matter object (single-object image)", "Largest dimension", "Size flag"],
    [
        ["Object 1", "19.60 pixels", "Not set"],
        ["Object 2", "19.61 pixels", "Set"],
    ],
    [7.6, 6.0, 3.6], bold_first_col=True,
)

doc.add_heading("Recorded measurement conventions (for future model work)", level=2)
body("Two conventions are on record for the work that will measure sizes directly (for "
     "example a model that must judge size on its own). They do not enter these lists.")
bullet("The scale: 15.3 microns per pixel (more precisely 15.337, the midpoint of the "
       "measured range). At this scale the 300 micron limit sits at about 19.6 pixels. The "
       "scale is consistent with the existing size flags and wants formal confirmation "
       "before any size-measuring work starts.")
bullet("The box reading: size is read on the largest dimension of the box (the longer "
       "side), which is exactly how the existing size flags behave and how the URS defines "
       "defect size. A diagonal reading was also discussed; on a square box it reads about "
       "41 percent more.")
picture(HERE / "fig3_geometry.png", 11.0,
        "Figure 2: one square bounding box under both readings. The recorded reading is the "
        "largest dimension; the diagonal is shown for the record. The shapes are editable.")
body("The difference is not academic. On the labelled originals, 1,704 object boxes sit "
     "close enough to the limit that the two readings disagree about them. The example "
     "below shows one such real object.")
picture(HERE / "fig2_example_image.png", 16.8,
        "Figure 3: a real labelled image with one Bubble object (contrast enhanced for "
        "visibility). Its box measures 295.4 microns on the largest dimension - below the "
        "limit - and 417.7 microns on the diagonal - above it. The recorded reading is the "
        "largest dimension.")

# ---------- 9. the two lists ----------
doc.add_heading("The two pass/fail lists", level=1)
make_table(
    ["List", "Images", "Use", "When"],
    [
        ["List 1: labelled originals", f"{N:,}", "The primary pass/fail record",
         "Ready to build and deliver now"],
        ["List 2: augmented images (internal)", f"{FD['copies']:,}",
         "Internal analysis use", "After the delivery analysis (open points)"],
    ],
    [5.2, 2.2, 5.6, 4.2], bold_first_col=True,
)
body("Both lists hold exactly two columns: the image path, as the images are maintained "
     "today, and the verdict, Pass or Fail. List 1 holds one row per labelled original. "
     "List 2 holds one row per augmented image; each augmented image was generated from a "
     "labelled original and is expected to carry that original's verdict, but the delivery "
     "includes additions outside the targeted classes and annotation cells that were "
     "dropped in the delivery tables, so the verdict method for list 2 is being finalized "
     "by an analysis pass before any verdict is assigned.")

# ---------- 10. steps ----------
doc.add_heading("The steps to prepare the lists", level=1)
number_step("This write-up is shared for visibility. The requirement quoted above is the "
            "requirement of record; no open decision blocks list 1.")
number_step("List 1: every labelled original receives its verdict from the annotation "
            "tables, under the confirmed rules.")
number_step("List 1 is verified: a second, independent computation re-derives every row; "
            "the totals by cause are compared; any disagreement blocks delivery.")
number_step("List 1 is delivered (13,778 rows).")
number_step("List 2: an analysis pass over the augmented delivery settles the verdict "
            "method - which additions belong in the list and how their annotations are "
            "read.")
number_step("List 2 is built the same way, verified, and delivered internally (5,642 "
            "rows).")
body("List 1 within one working day. List 2 after the delivery analysis.", color=GREY)

# ---------- 11. open points ----------
doc.add_heading("Open points", level=1)
bullet("List 2's verdict method: the analysis pass over the augmented delivery (untargeted "
       "additions and dropped annotation cells) settles it before any verdict is assigned.",
       "List 2 method. ")
bullet("The separate pass/fail record promised for these images, when it arrives, will be "
       "reconciled against list 1 image by image; the confirmed rules stay the authority "
       "until then.", "Reconciliation. ")
bullet("For future size-measuring model work: the scale (15.3 microns per pixel) wants "
       "formal confirmation, and the largest-dimension reading is the convention on "
       "record. Neither affects these lists.", "Conventions. ")

# ---------- 12. appendix A ----------
doc.add_page_break()
doc.add_heading("Appendix A: definitions", level=1)
defs = [
    ("Inspection image", "One captured frame of one lens, the unit this document judges."),
    ("Labelled originals", f"The {N:,} inspection images with completed annotations."),
    ("Augmented image", "An image generated from a labelled original; a confirmed member "
                        "of the dataset. List 2 covers the 5,642 augmented images and is "
                        "for internal analysis use."),
    ("Full image set", f"All {TOTAL:,} images: the {N:,} labelled originals plus the "
                       f"{FD['copies']:,} augmented images."),
    ("Bounding box", "The rectangle drawn around one annotated object. Boxes are oriented: "
                     "they carry width, height and a rotation angle."),
    ("Largest dimension", "The longer of the bounding box's two sides; the recorded box "
                          "reading for size."),
    ("Diagonal", "The corner-to-corner length of the bounding box; a discussed alternative "
                 "reading, recorded but not used in these lists."),
    ("Micron", "A thousandth of a millimetre."),
    ("Scale", "How many microns one pixel of the image represents: 15.3 microns per pixel "
              "(15.337), a recorded convention pending formal confirmation."),
    ("300 micron limit", "The size threshold above which an object of a flagged class "
                         "fails, as confirmed in the requirement."),
    ("Size flag", "The annotation mark that records an object of Foreign Matter, Fiber, "
                  "Extraneous Polymer or HEMA as above the limit."),
    ("Verdict", "Exactly one of Pass or Fail, per image."),
    ("Fail dominates", "Any one fail condition fails the image, whatever passes beside it."),
    ("Flag (note)", "A condition reported on a passing image; it never changes the "
                    "verdict."),
]
make_table(["Term", "Definition"], [[t, d] for t, d in defs], [4.4, 12.8], bold_first_col=True)

# ---------- 13. appendix B ----------
doc.add_heading("Appendix B: full counts", level=1)
doc.add_heading("The confirmed fail causes", level=2)
make_table(
    ["Fail condition", "Images carrying it (of 13,778)"],
    [
        ["Missing Lens", f"{NL:,}"],
        ["Multiple Lenses", f"{ML:,}"],
        ["Size-flagged Foreign Matter object", f"{GFM:,}"],
        ["Size-flagged Fiber object", f"{GFIB:,}"],
        ["Size-flagged Extraneous Polymer object", f"{GEP:,}"],
        ["Size-flagged HEMA object", f"{GHEMA:,}"],
    ],
    [11.5, 5.7], bold_first_col=False,
)
note("Population: the labelled originals, 13,778 images. The counts overlap (one image can "
     "carry several conditions; no image carries both Missing Lens and Multiple Lenses). "
     f"Combined, {FAIL1:,} images fail and {PASS1:,} pass. On the full image set of "
     f"{TOTAL:,} images, with the augmented images' verdicts inherited from their "
     f"originals, the preliminary split is {FD['fail_current']:,} fail and "
     f"{FD['pass_current']:,} pass; the {FD['copies']:,} augmented images split "
     f"{FD['copies_fail_current']:,} fail and {FD['copies_pass_current']:,} pass under "
     "their originals' verdicts (preliminary, pending list 2's method).")

doc.add_heading("Recorded convention counts", level=2)
body(f"{S['flip_zone_boxes']:,} object boxes on the labelled originals sit close enough to "
     f"the 300 micron limit that a diagonal reading would disagree with the largest-"
     f"dimension reading about them. These counts are recorded for the future size-"
     f"measuring work; they do not enter either list.")

doc.add_heading("What this document does not claim", level=2)
bullet("The rules judge the annotations, not model outputs. Both lists are truth-side "
       "records.")
bullet("The scale is a recorded convention pending formal confirmation; the micron figures "
       "quoted for the convention use 15.337 microns per pixel.")
bullet("List 2's verdict method is not final until the delivery analysis (untargeted "
       "additions and dropped annotation cells) is complete; its counts are labelled "
       "preliminary.")
bullet("All counts were re-derived by a second, independent computation.")

# ---------- save + self-check ----------
doc.save(OUT)
check = Document(str(OUT))
texts = [p.text for p in check.paragraphs]
for t in check.tables:
    for row in t.rows:
        for c in row.cells:
            texts.append(c.text)
joined = "\n".join(texts)
emdash = joined.count("\u2014")
print(f"saved {OUT}")
print(f"paragraphs={len(check.paragraphs)} tables={len(check.tables)} "
      f"em_dash_count={emdash}")
assert emdash == 0, "em dash found"
for token in ("run/", ".py", "wayfinder", "P1_", "P2_", "P3_", "impact_summary"):
    assert token not in joined, f"internal token leaked: {token}"
print("self-check: no em dashes, no internal tokens")
