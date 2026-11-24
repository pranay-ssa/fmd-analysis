#!/usr/bin/env python3
"""Build the frozen dataset crop audit report as a Word document."""
from __future__ import annotations

import os

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

BASE = r"D:/fmd-analysis"
FIG = os.path.join(BASE, "run/frozen_crop_eda_20261123/figures")
OUT = os.path.join(BASE, "reports/preprocessing/frozen_crop_audit_20261123.docx")

NAVY = RGBColor(0x1F, 0x38, 0x64)
GREY = RGBColor(0x59, 0x59, 0x59)
RED = RGBColor(0xB0, 0x1E, 0x1E)
GREEN = RGBColor(0x1E, 0x6B, 0x3A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

doc = Document()

# ---------- page and base styles ----------
sec = doc.sections[0]
sec.page_height = Cm(29.7)
sec.page_width = Cm(21.0)
sec.top_margin = Cm(2.0)
sec.bottom_margin = Cm(1.9)
sec.left_margin = Cm(2.0)
sec.right_margin = Cm(2.0)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.12

for name, size, color, before, after in [
    ("Heading 1", 16, NAVY, 16, 6),
    ("Heading 2", 12.5, NAVY, 12, 4),
    ("Heading 3", 11, NAVY, 10, 3),
]:
    st = styles[name]
    st.font.name = "Calibri"
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = color
    st.paragraph_format.space_before = Pt(before)
    st.paragraph_format.space_after = Pt(after)
    st.paragraph_format.keep_with_next = True


def p(text="", bold=False, italic=False, size=None, color=None, align=None, space_after=None):
    par = doc.add_paragraph()
    run = par.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    if align is not None:
        par.alignment = align
    if space_after is not None:
        par.paragraph_format.space_after = Pt(space_after)
    return par


def lead(label, text):
    par = doc.add_paragraph()
    r = par.add_run(label)
    r.bold = True
    par.add_run(text)
    return par


def bullet(text, bold_prefix=None):
    par = doc.add_paragraph(style="List Bullet")
    if bold_prefix:
        r = par.add_run(bold_prefix)
        r.bold = True
    par.add_run(text)
    return par


_num = 0


def start_numbered_list():
    global _num
    _num = 0


def numbered(text, bold_prefix=None):
    global _num
    _num += 1
    par = doc.add_paragraph()
    par.paragraph_format.left_indent = Cm(0.75)
    par.paragraph_format.first_line_indent = Cm(-0.75)
    par.paragraph_format.space_after = Pt(4)
    r = par.add_run(f"{_num}. ")
    r.bold = True
    if bold_prefix:
        r = par.add_run(bold_prefix)
        r.bold = True
    par.add_run(text)
    return par


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)


def set_cell_margins(table, top=40, bottom=40, left=70, right=70):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for side, value in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(value))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)


def table(headers, rows, widths=None, font_size=9, caption=None, align_right=None, highlight_rows=None):
    if caption:
        cap = doc.add_paragraph()
        r = cap.add_run(caption)
        r.bold = True
        r.font.size = Pt(9)
        r.font.color.rgb = NAVY
        cap.paragraph_format.space_before = Pt(8)
        cap.paragraph_format.space_after = Pt(3)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    set_cell_margins(t)
    hdr = t.rows[0]
    repeat_header(hdr)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.text = ""
        par = c.paragraphs[0]
        run = par.add_run(h)
        run.bold = True
        run.font.size = Pt(font_size)
        run.font.color.rgb = WHITE
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER if i else WD_ALIGN_PARAGRAPH.LEFT
        shade(c, "1F3864")
    for ridx, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            c = cells[i]
            c.text = ""
            par = c.paragraphs[0]
            run = par.add_run(str(val))
            run.font.size = Pt(font_size)
            if ridx % 2 == 1:
                shade(c, "F2F2F2")
            if highlight_rows and ridx in highlight_rows:
                shade(c, "FFF2CC")
            if i and align_right is not None and i in align_right:
                par.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(filename, caption, width=6.3):
    path = os.path.join(FIG, filename)
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = par.add_run()
    run.add_picture(path, width=Inches(width))
    cap = doc.add_paragraph()
    r = cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(8.5)
    r.font.color.rgb = GREY
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(10)
    return par


def callout(title, text, fill="EAF1FB", border="1F3864"):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = t.rows[0].cells[0]
    cell.text = ""
    shade(cell, fill)
    par = cell.paragraphs[0]
    r = par.add_run(title)
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = NAVY
    par.add_run("\n")
    r2 = par.add_run(text)
    r2.font.size = Pt(9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def page_break():
    doc.add_page_break()


def add_field(run, field):
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = field
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(txt)
    run._r.append(fld_end)


def add_toc():
    par = doc.add_paragraph()
    run = par.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "Right-click here and choose Update Field to build the contents."
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(txt)
    run._r.append(fld_end)


# ---------- header, footer ----------
header = sec.header
hp = header.paragraphs[0]
hp.text = "Frozen dataset crop audit"
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
for r in hp.runs:
    r.font.size = Pt(8)
    r.font.color.rgb = GREY
    r.font.name = "Calibri"

footer = sec.footer
fp = footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("Frozen dataset crop audit  |  Page ")
r.font.size = Pt(8)
r.font.color.rgb = GREY
add_field(fp.add_run(), "PAGE")
r = fp.add_run(" of ")
r.font.size = Pt(8)
r.font.color.rgb = GREY
add_field(fp.add_run(), "NUMPAGES")

# update fields on open
settings = doc.settings.element
update = OxmlElement("w:updateFields")
update.set(qn("w:val"), "true")
settings.append(update)

# =====================================================================
# COVER
# =====================================================================
for _ in range(5):
    doc.add_paragraph()
p("FROZEN DATASET CROP AUDIT", bold=True, size=26, color=NAVY, align=WD_ALIGN_PARAGRAPH.LEFT)
p("Does the single-size crop keep the lens, the solution and the border?", bold=False, size=15, color=GREY)
doc.add_paragraph()
p("50 percent sample: 6,815 pictures", size=11)
p("23 November 2026", size=11)
p("Draft for review", size=11, color=RED)
doc.add_paragraph()
p("Scope: the fixed-size crop currently in the pipeline, the 50 percent conversion on the frozen dataset, "
  "and the checks needed before the remaining half is converted.", size=10, color=GREY)
page_break()

# =====================================================================
# CONTENTS
# =====================================================================
doc.add_heading("Contents", level=1)
add_toc()
p("If the page numbers are empty, right-click the contents and choose Update Field. The document is set to update "
  "fields when it opens.", italic=True, size=9, color=GREY)
page_break()

# =====================================================================
# 1. SUMMARY
# =====================================================================
doc.add_heading("1. Summary", level=1)
p("The crop is a pure window select. It copies pixels and changes nothing, and that part is proven: all 6,815 "
  "files match their recorded pixel checksum, and 350 randomly re-sliced crops are identical to the source. "
  "The problem is not the pixels. It is what the window is pointed at.")
callout("The finding in one line",
        "473 of 6,562 non-blank pictures (7.2 percent) have part of the lens body outside the crop. "
        "55 lose more than 1 percent of the lens body, 9 lose more than 5 percent, 4 lose more than 10 percent, "
        "and the worst case loses 25.5 percent. A picture can lose a quarter of its lens and still pass the box "
        "check, because the boxes sit on defects, not on the lens edge.")
p("The cause is the content mask, not the window size alone. The detector keeps only bright components: threshold "
  "above 3, at least 500 pixels, mean at least 15 (retry 13). On a bright lens that is the whole lens. On a dark "
  "or off-centre cavity the lens body sits at pixel values 1 to 3 and its mean falls below 15, so the mean gate "
  "rejects it. What remains are bright fragments: a rim strip, a glint, a reflection. The content box is built "
  "from those fragments, the window is centred on them, and the dim lens body is left outside.")
p("This also explains the off-centre cases that a first pass found in Cavity Off Center and Package Misalignment. "
  "That pass measured the distance between the largest bright blob and the union of bright blobs. On these frames "
  "the largest bright blob is a rim strip, not the lens, so the distance was real but the object was wrong. "
  "Centring the window on that strip would not fix the crop. Including the dim lens body in the mask is the fix.")
table(
    ["Check", "Result", "Population"],
    [
        ["Pixel identity", "6,815 of 6,815 checksums match; 350 of 350 source slices identical", "6,815 crops"],
        ["Annotation boxes", "4,953 of 4,974 pictures have every box inside (99.58 percent); 21 boxes clipped, 20 HEMA and 1 Bubble", "4,974 box pictures"],
        ["Lens body cut", "473 any cut (7.2 percent); 55 over 1 percent; 9 over 5 percent; 4 over 10 percent; worst 25.5 percent", "6,562 with a measured lens body"],
        ["Lens body offset", "524 over 100 px (8.0 percent); 113 over 200 px (1.7 percent); 37 over 400 px (0.56 percent)", "6,562"],
        ["Detector settings", "3 / 500 / 15 / 13 unchanged by the grid and the full t=2 check", "3,000 grid, 6,815 t=2"],
        ["View Obstructed window", "1,496 x 1,296 against a 1,896 x 1,389 lens; 11 of 28 lose over 1 percent, 3 over 10 percent", "28 measured View Obstructed frames"],
    ],
    widths=[1.45, 3.75, 1.35],
    caption="Table 1. The checks, and what each one proves.",
)
p("The practical meaning:", bold=True)
bullet("The crop can be shipped as a lossless window select. That claim holds.")
bullet("It cannot be shipped as a crop that always contains the lens. The current mask misses the dim body on "
       "dark frames, and the boxes do not catch it.")
bullet("View Obstructed is the worst class: the window is smaller than the lens, and the miss is structural, not "
       "a rare edge case. Cavity Off Center is the worst class for centring: 142 of 239 measured frames place the "
       "lens more than 100 px from the crop centre.")
bullet("The fix is a mask that includes the dim body, then a re-derived window size, then a re-crop and a repeat "
       "of the same audit. The detector thresholds do not need to change.")
p("Do not convert the remaining half with the current rule. The 6,815 crops on disk are safe as pixels and unsafe "
  "as content on the affected frames. The next step is a corrected 50 percent run into a temporary folder, "
  "measured with the same lens-body audit, before the full conversion.", bold=False)

# =====================================================================
# 2. METHOD
# =====================================================================
doc.add_heading("2. What the preprocessing does", level=1)
p("Each source picture is a 2,448 x 2,048 8-bit BMP with one lens in a black border. Between 60 and 90 percent of "
  "the frame is black. The crop has one job: remove that black without changing the picture.")
p("The method, in five steps:", bold=True)
start_numbered_list()
numbered("Threshold the frame at pixel value above 3. The threshold is deliberately low. Otsu lands near 35 and "
         "cuts the dim rim of the lens, so it is not used.", "Threshold. ")
numbered("Label connected components. Keep a component if it has at least 500 pixels and a mean of at least 15. "
         "If nothing passes, retry the mean at 13.", "Components. ")
numbered("Take one box around all kept components. This is the content box.", "Union. ")
numbered("Place the class window on that box, clamp it to the frame, and expand it by 45 px if content does not "
         "fit. The expansion is flagged.", "Window. ")
numbered("Write the window as a BMP. No resize, no enhancement, no colour conversion.", "Copy. ")
p("The method does not use CLAHE, a sigmoid curve, Lab, HSV, or an illumination guard. Those were proposed at "
  "different points; the code contains none of them. The only guard is the 45 px no-loss expansion, which exists "
  "to stop the window cutting content that the detector kept. It cannot protect content the detector rejected.")
p("The single-size rule is one window per picture: the largest canonical window among the picture's classes. "
  "The nominal border is 120 px. The earlier multi-size version produced three sizes with 45, 80 and 120 px "
  "margins; it was dropped for simplicity, because one rule and one table are easier to maintain than a margin "
  "table plus a size table. On the frozen data the single-size version costs 37.2 GB against 31.5 GB for "
  "multi-size, 18.2 percent more, which is small against the downstream resizes to 224 px and 1,280 px.")
doc.add_heading("2.1 Why single-size, and what the crop buys", level=2)
p("The original decision was made on about 1,400 pictures. The frozen set is 13,631, so this audit re-tests the "
  "same rule at roughly ten times the data. The old evidence had three parts.")
bullet("Single-to-single scored 97.51 percent on a 12-class lens presentation test (ResNet50-SE, 50 epochs, 201 test "
       "pictures) against 91.54 percent for multi-to-single at 20 epochs and 88.56 percent at 50. The comparison "
       "mixed epoch counts, so it is supporting evidence, not a clean single-variable ablation.", "Accuracy. ")
bullet("On the old data, single-size cost 3.00 GB against 2.48 GB for multi-size, 21.2 percent more, 0.52 GB. On the "
       "frozen set the ratio is 37.2 against 31.5 GB, 18.2 percent more. The absolute cost grew; the ratio did not.",
       "Storage. ")
bullet("At 20 epochs the crop mattered a lot: full frames scored 47.26 percent against 84.58 to 85.57 percent for "
       "cropped. At 50 epochs the gap closed to 87.06 against 86.57 to 87.06 percent. Inference latency was flat at "
       "1.2 to 1.5 ms per picture either way. The crop is an accuracy aid at short training budgets, not a speed aid.",
       "Training. ")
table(
    ["Run measure", "Value"],
    [
        ["Pictures converted", "6,815"],
        ["Status ok", "6,577"],
        ["Status blank", "215"],
        ["Status expanded", "23"],
        ["Output size", "18.679 GB"],
        ["Elapsed", "174.6 s, about 39 pictures per second"],
        ["Crop size, median", "2.53 MB"],
        ["Pixel checksum failures", "0"],
    ],
    widths=[2.4, 4.1],
    caption="Table 2. The 50 percent conversion, as executed.",
)

# =====================================================================
# 3. TEST
# =====================================================================
doc.add_heading("3. The test", level=1)
p("The frozen set has 13,631 pictures and a 17-column label table, split 9,537 train, 2,049 validation and 2,045 "
  "test. The 50 percent sample is 6,815 pictures, drawn at random from all 13,631 before the conversion. Of those, "
  "4,974 carry annotation boxes; the rest are tagged but have no boxes. The annotation files hold 119,292 boxes "
  "over 10,032 pictures.")
p("Three checks were run, and they answer three different questions:", bold=True)
bullet("Every box inside the window. This uses the rotated-box corner union per label. It answers whether the crop "
       "cuts an annotated defect.")
bullet("Every pixel identical to the source. This compares the saved BMP with the recorded checksum, and re-slices "
       "a random sample from the source for an exact comparison. It answers whether the crop changes values.")
bullet("Every lens body inside the window. This builds the dim component at pixel value above 1 that contains the "
       "bright seed, and counts how much of it falls outside the window. It answers whether the crop cuts the "
       "object the boxes sit on.")
p("The third check is the new one. The first two were already passing, and that is exactly why the gap survived: "
  "a crop can contain every annotated defect and still cut the lens, because no box marks the lens edge.")

# =====================================================================
# 4. DETECTOR
# =====================================================================
doc.add_heading("4. The detector settings hold", level=1)
p("A 19-cell grid varied threshold, mean, minimum size and recovery on 3,000 random pictures. The current cell is "
  "the best balance of blanks, lost boxes, false content and area. The table shows the nine cells that matter.")
table(
    ["Threshold / mean / size", "Blank", "Boxes lost", "Boxes in content + 45 px", "Near-black false content", "Median content area"],
    [
        ["2 / 15 / 500", "3.63%", "52", "97.6%", "21.6%", "1.660 M"],
        ["3 / 15 / 500 (current)", "3.30%", "66", "97.0%", "26.4%", "1.646 M"],
        ["5 / 15 / 500", "2.43%", "85", "96.1%", "43.8%", "1.619 M"],
        ["8 / 15 / 500", "1.77%", "103", "95.3%", "62.7%", "1.597 M"],
        ["3 / 18 / 500", "4.47%", "66", "97.0%", "14.5%", "1.646 M"],
        ["3 / 10 / 500", "1.40%", "61", "97.2%", "63.6%", "1.646 M"],
        ["3 / 15 / 250", "3.30%", "66", "97.0%", "26.4%", "1.646 M"],
        ["3 / 15 / 1000", "3.40%", "66", "97.0%", "25.5%", "1.646 M"],
        ["3 / 15 / 500, recovery 10", "2.27%", "66", "97.0%", "41.8%", "1.646 M"],
    ],
    widths=[1.75, 0.75, 0.8, 1.3, 1.2, 1.1],
    caption="Table 3. Nine cells from the 19-cell detector grid, 3,000 pictures, 2,471 with boxes.",
    highlight_rows=[1],
)
p("The full 6,815 check at threshold 2 settles the only close call. Threshold 2 blanks 248 pictures against 215, "
  "adds 35 blanks (32 Cavity Off Center, 3 Package Misalignment) and rescues 2, for a containment gain under "
  "0.2 points. That is not a trade worth making. Threshold 3, size 500, mean 15, recovery 13 stays.")
p("The mean gate is the part that matters for this report. Mean 18 reduces near-black false content from 26 to "
  "14 percent, but blanks 4.5 percent of frames. Mean 10 raises false content to 64 percent. The gate is doing "
  "its job against noise. It is also the gate that rejects a dim lens body whose mean is below 15. The grid "
  "measured the cost in blanks and false content; it did not measure the cost in lens body, because it only "
  "counted bright boxes. Section 6 measures that cost.")

# =====================================================================
# 5. BOXES, TAGS, PIXELS
# =====================================================================
doc.add_heading("5. Boxes, tags and pixels", level=1)
doc.add_heading("5.1 Annotation boxes", level=2)
p("Of 4,974 pictures with boxes, 4,953 have every box inside the crop, 99.58 percent. Twenty-one boxes in 21 "
  "pictures fall outside. They are almost all HEMA fragments, and the two inspected cases are loose boxes over "
  "empty background, not a crop that cut a real object.")
table(
    ["Label", "Boxes outside", "Reading"],
    [
        ["HEMA Fragment (P3_HE)", "20", "Loose boxes, two inspected over empty background"],
        ["Bubble (P2_BB)", "1", "One box at the edge"],
        ["All other labels", "0", "No clip in the remaining 15 classes"],
        ["Total", "21", "21 of 4,974 pictures, 99.58 percent clear"],
    ],
    widths=[2.0, 1.2, 3.3],
    caption="Table 4. The box check, by label.",
)
doc.add_heading("5.2 Pixel identity", level=2)
p("All 6,815 written files match the pixel checksum recorded when they were written. The verifier re-read 350 "
  "random crops, re-sliced the same rectangle from the source, and compared every pixel; all 350 are identical. "
  "The crop is a window select, not a resample or an enhancement.")
doc.add_heading("5.3 Tags", level=2)
p("The labels are stored in the split table and are untouched by cropping. What a crop can change is the evidence "
  "for a position tag. A lens-centred crop removes the frame reference that makes Lens Off Center, Cavity Off "
  "Center and Package Misalignment visible. The window coordinates and the content offset are in the manifest, so "
  "the position is preserved numerically. If a model has to learn those tags from pixels, the offset has to be an "
  "input feature or a second context channel; the crop alone cannot carry it.")
callout("The gap the first two checks leave",
        "The box check covers annotated defects. The pixel check covers values. Neither covers the lens body. "
        "A picture can pass both and still lose a quarter of its lens, and that is what Section 6 found.",
        fill="FDECEA", border="B01E1E")

# =====================================================================
# 6. LENS BODY CUT
# =====================================================================
doc.add_heading("6. The lens body is cut", level=1)
p("The check started from a visual review of the extremes, not from a threshold. The Cavity Off Center frames "
  "that the first pass called off-centre looked nearly black in the saved crop. The bright blob that the detector "
  "called the main object was a narrow rim strip. The lens body was faint, and part of it was outside the window.")
p("The measurement is direct. Take the centre of the largest kept bright blob as a seed. Build the connected "
  "component at pixel value above 1 that contains the seed. That component is the lens body plus the lit solution "
  "around it. Count its pixels outside the crop window. The share outside is the cut share. The check ran on all "
  "6,815 pictures in 197 seconds.")
table(
    ["Cut share of the lens body", "Pictures", "Share of 6,562"],
    [
        ["Any cut", "473", "7.2%"],
        ["More than 1%", "55", "0.84%"],
        ["More than 5%", "9", "0.14%"],
        ["More than 10%", "4", "0.06%"],
        ["More than 25%", "1", "0.015%"],
        ["Worst case", "25.5%", "1 picture"],
    ],
    widths=[2.4, 1.6, 1.6],
    caption="Table 5. Lens-body cut, 6,562 non-blank pictures with a measured lens body.",
    highlight_rows=[1, 2],
)
p("The offset is the distance between the lens-body centre and the crop centre. It is the cleaner measure of "
  "centring, because it does not depend on which bright fragment happened to be largest: 524 pictures are over "
  "100 px (8.0 percent), 113 over 200 px (1.7 percent), 37 over 400 px (0.56 percent), maximum 816 px.")
table(
    ["Tag", "Frames", "Any cut", "Over 1%", "Over 5%", "Over 10%", "Offset over 100 px"],
    [
        ["Missing Primary Package", "732", "27", "8", "1", "0", "16"],
        ["Multiple Lenses", "726", "48", "12", "0", "0", "74"],
        ["Lens Off Center", "748", "59", "10", "0", "0", "71"],
        ["Dirty Camera", "1,030", "180", "16", "0", "0", "250"],
        ["Missing Lens", "385", "47", "9", "0", "0", "4"],
        ["Folded Lens", "271", "17", "4", "0", "0", "30"],
        ["Low Dose Obstructing ROI", "1,030", "153", "5", "0", "0", "15"],
        ["Cavity Off Center", "239", "3", "1", "1", "0", "142"],
        ["View Obstructed", "28", "15", "11", "5", "3", "13"],
        ["Package Misalignment", "548", "8", "2", "1", "0", "117"],
        ["No LP tag (OOI only)", "2,211", "64", "1", "1", "1", "3"],
    ],
    widths=[1.9, 0.75, 0.7, 0.65, 0.65, 0.6, 1.05],
    caption="Table 6. Lens-body cut by LP tag. A picture can carry several tags, so rows overlap; the unique total is 473.",
    align_right={1, 2, 3, 4, 5, 6},
)
p("Read the tag table with its population. View Obstructed has only 28 frames with a measurable lens body, "
  "because most of that class is blank. Of those 28, 11 lose more than 1 percent and 3 lose more than 10 percent. "
  "That is a structural window problem, not a rare edge case. Cavity Off Center has 239 measurable frames; only 3 "
  "cut the body, but 142 place it more than 100 px from the crop centre. Multiple Lenses and Lens Off Center each "
  "lose more than 1 percent in 10 to 12 frames, which is the next group to inspect after the mask fix.")

doc.add_heading("6.1 The worst case: View Obstructed", level=2)
p("The worst frame is a View Obstructed picture. The lens body is 1,896 x 1,389 px. The class window is 1,496 x "
  "1,296. The window cannot contain the lens, and the measurement puts 25.5 percent of the body outside: 367,618 "
  "pixels, cut on the left, right and bottom. The lens also touches the frame bottom, so no window can add a "
  "bottom margin; the window can only stop cutting the top and sides.")
figure("fig6_fov_cut.png",
       "Figure 1. The View Obstructed worst case. Blue is the current crop. Green is the lens body inside it, red is "
       "the lens body outside it, orange is the bright blobs the detector kept. White is a proposed 1,920 x 1,750 "
       "window; it contains the lens width and the frame edge fixes the bottom. The red at the bottom edge is the "
       "frame boundary, not a recoverable margin.", width=6.3)
figure("fig6_fov_cut_crop.png",
       "Figure 2. The same frame as saved by the current crop. The lens is barely visible because most of its body is "
       "dark; the left, right and bottom of the body are outside this window.", width=4.6)
p("The class window is the direct cause here. The bright-content rule proposed 1,760 x 1,744 for View Obstructed, "
  "which is directionally right but still 136 px narrower than the 1,896 px lens. A 1,920 x 1,750 window contains "
  "this frame. That number is a demonstration, not yet a class value; it has to be re-derived from the dim body "
  "across the class, not from the bright content.")

doc.add_heading("6.2 The centring case: Cavity Off Center", level=2)
p("The Cavity case is different. The window is large enough, 1,704 x 1,564, but it is pointed at the wrong place. "
  "The lens body is at the left, 399 to 798 px. The bright fragments are a rim strip and a glint. A separate lit "
  "object sits about 780 px to the right, and the union of the fragments and that object pulls the window right. "
  "The result cuts 9.7 percent of the lens body on the left, 17,073 pixels, and places the body centre 740 px from "
  "the crop centre.")
figure("fig7_cavity_cut.png",
       "Figure 3. Cavity Off Center. The blue window is shifted right by the bright fragments and a second lit "
       "object. The red strip at the left is the 9.7 percent of the lens body outside the crop. Green is the part "
       "inside. Orange boxes are the bright blobs the detector kept, none of which is the lens body.", width=6.3)
figure("fig7_cavity_cut_crop.png",
       "Figure 4. The saved crop. The red strip is gone; the lens body is at the left edge, and most of the frame is "
       "black. A person would not call this a centred lens crop.", width=4.6)
p("This is the same mechanism the first pass called off-centre. The first pass measured the shift between the "
  "largest bright blob and the union, and proposed centring the window on the largest blob. That proposal is "
  "withdrawn. On this frame the largest bright blob is a rim strip, not the lens. Centring on it would move the "
  "window onto the strip and cut the body on the other side. The correct order is to include the body first, then "
  "centre on it.")
doc.add_heading("6.3 The normal case", level=2)
p("On a bright lens the method works exactly as intended. The lens body is 1,275,431 px, the crop is 1,596 x "
  "1,584, the body is 1.6 px from the crop centre, and nothing is cut.")
figure("fig8_normal_lens.png",
       "Figure 5. A normal frame. The green lens body is entirely inside the blue crop; the orange box is the bright "
       "component the detector kept, which in this case is the lens itself. No red.", width=6.3)

doc.add_heading("6.4 Why the mean gate rejects the body", level=2)
p("One Cavity frame shows the mechanism in numbers. The lens body at threshold above 3 is 231,768 px, but its mean "
  "is below 15, so the mean gate rejects it. What passes are a 56,316 px rim strip and a 725 px glint. The body at "
  "threshold above 1 is 341,003 px and contains the seed. The pixel mix of that frame is 82.3 percent at 0, 7.5 "
  "percent at 1, 2.95 percent at 2, 0.78 percent at 3, and 2.31 percent between 4 and 10. The body is real, "
  "connected, and inside the frame. It is simply dim.")
table(
    ["Threshold", "Component containing the seed", "Mean gate", "Kept by the current mask"],
    [
        ["Above 3", "231,768 px", "Below 15", "No, rejected"],
        ["Above 3, kept pieces", "56,316 px strip plus 725 px glint", "Above 15", "Yes, these set the box"],
        ["Above 1", "341,003 px", "Not applied", "No, outside the current rule"],
        ["Above 2", "251,758 px", "Not applied", "No, outside the current rule"],
    ],
    widths=[1.3, 2.4, 1.2, 1.5],
    caption="Table 7. One Cavity frame: the body is present at low thresholds and rejected by the mean gate.",
)

# =====================================================================
# 7. THE FIX
# =====================================================================
doc.add_heading("7. The fix", level=1)
p("The fix has to change the mask before it changes the window. A larger window on the same fragments would still "
  "be pointed at the fragments; a better-centred window on the fragments would be worse. The sequence is:")
start_numbered_list()
numbered("Include the dim body. Grow the mask from the bright seeds at a low threshold, or change the gate so a "
         "large dim component is kept. Test both on the 50 percent before choosing.", "Mask. ")
numbered("Re-derive the window size from the body, not from the bright content. View Obstructed is the first "
         "class to redo, because its current window is smaller than the lens.", "Size. ")
numbered("Restore the border assert as a warning. It catches lit content left outside the crop and would have "
         "flagged the View Obstructed frame.", "Guard. ")
numbered("Re-crop the 50 percent into a temporary folder and run the same three checks: lens body, boxes, pixels. "
         "Do not overwrite the current crops.", "Re-run. ")
numbered("Only then choose between fixed-size and content-relative output, using the corrected body mask.", "Policy. ")
p("Two candidate masks:", bold=True)
bullet("Region grow at above 1 from the bright seeds. The component is the body. It is simple and it follows the "
       "actual object. The risk is that the low threshold connects the body to the solution or to a neighbouring "
       "object; the audit will show it as an inflated body, and the visual check will confirm it.", "Candidate A: ")
bullet("Size-only gate at above 3 with a larger minimum, for example 5,000 px, and no mean gate. The 231,768 px "
       "body would pass and small noise would not. The risk is that a large dark artefact passes too. The grid "
       "already shows that mean is what separates noise from content, so this candidate needs a size sweep.",
       "Candidate B: ")
p("The acceptance criteria are deliberately strict. A crop that loses one percent of the body is still a crop that "
  "cuts the lens, and the point of the exercise is to stop that.")
table(
    ["Criterion", "Target", "Why"],
    [
        ["Lens body cut over 1%", "0 pictures", "The current rule cuts 55"],
        ["Lens body cut over 5%", "0 pictures", "The current rule cuts 9"],
        ["Box pictures all inside", "At least 4,953 of 4,974", "Do not trade the lens fix for box clips"],
        ["Blank rate", "No worse than 3.2%", "The current run is 3.15%"],
        ["Full projection storage", "Within 2% of 37.3 GB", "The current projection is 37.3 GB"],
        ["Visual check", "10 random frames per class", "The numbers do not replace looking"],
    ],
    widths=[2.1, 1.7, 2.3],
    caption="Table 8. Acceptance criteria for the corrected 50 percent run.",
)

# =====================================================================
# 8. WINDOW POLICY
# =====================================================================
doc.add_heading("8. Window policy and scalability", level=1)
p("The window policy was measured on the bright content before the lens-body problem was known. The numbers are "
  "still useful, but they describe the bright mask, not the corrected one. They are a lower bound on the sizes "
  "the corrected mask will need.")
table(
    ["Policy", "All boxes in", "Storage, full", "Content / window", "Spread p5 to p95", "Expansions"],
    [
        ["A. Hand-tuned per class, current", "99.43%", "37.3 GB", "0.82", "0.207", "0.4%"],
        ["B. Auto p99+90 per class", "99.47%", "37.0 GB", "0.78", "0.196", "0.1%"],
        ["D. Universal 1600", "99.39%", "34.9 GB", "0.81", "0.213", "1.3%"],
        ["E. Universal 1800", "99.68%", "44.2 GB", "0.72", "0.189", "0.1%"],
        ["F. Universal 2020 x 2048", "99.88%", "56.4 GB", "0.64", "0.169", "0"],
        ["G. Content plus 180 px per side", "99.35%", "36.5 GB", "0.78", "0.048", "0"],
    ],
    widths=[2.05, 0.95, 1.0, 1.0, 1.05, 0.75],
    caption="Table 9. Seven window policies, calibrated on one half and scored on the other, bright mask.",
)
p("The 180 px in policy G is not a replacement for the 120 px border in policy A. They belong to different rules. "
  "The 120 px was the nominal border inside the fixed per-class windows; the measured effective margin is about "
  "147 px. The 180 px is the margin in a content-relative crop, where the output size varies with the lens and is "
  "then resized downstream. Policy G gave a four-times tighter content-to-window ratio, which is the scalability "
  "benefit, but it was measured on the bright fragments. On a dark frame a 180 px crop around the fragments would "
  "be tighter and cut more of the body. Policy G must be re-measured on the body mask.")
p("For a new class, 100 annotated pictures are the practical minimum for a stable window. At 10 pictures the "
  "expansion rate is 20 to 26 percent, at 25 it is 7 to 12 percent, at 50 it is 3 to 8 percent, at 100 it is 1.4 to "
  "2.9 percent, and at 200 it is 1 to 2.5 percent.")
table(
    ["Calibration pictures", "10", "25", "50", "100", "200"],
    [
        ["Bubble", "20.7%", "8.5%", "4.7%", "2.9%", "2.5%"],
        ["Fiber", "21.4%", "9.2%", "5.4%", "1.6%", "1.1%"],
        ["Folded Lens", "23.9%", "7.2%", "2.8%", "1.4%", "-"],
        ["Package Misalignment", "20.1%", "9.6%", "3.3%", "1.5%", "0.8%"],
    ],
    widths=[2.2, 0.9, 0.9, 0.9, 0.9, 0.9],
    caption="Table 10. Held-out expansion rate against the number of pictures used to derive the window.",
)
p("The per-class table below is the bright-content auto rule. It shows the direction: most current windows are "
  "larger than the bright content needs, because they carry the old padding; View Obstructed and Missing Lens are "
  "the two that are too small. Every value has to be re-derived after the body mask is fixed, and View Obstructed "
  "is already known to need more than the 1,760 x 1,744 shown here.")
table(
    ["Class", "Current", "Auto p99+90", "Area change"],
    [
        ["Bubble", "1,560 x 1,532", "1,568 x 1,500", "-1.6%"],
        ["Bubble Cluster", "1,596 x 1,584", "1,556 x 1,448", "-10.9%"],
        ["Foreign Matter", "1,556 x 1,784", "1,564 x 1,580", "-11.0%"],
        ["Dirty Camera", "1,876 x 1,716", "1,612 x 1,648", "-17.5%"],
        ["Low Dose Obstructing", "1,548 x 1,528", "1,532 x 1,452", "-6.0%"],
        ["Lens Off Center", "1,580 x 1,560", "1,532 x 1,436", "-10.7%"],
        ["Missing Primary Package", "1,520 x 1,516", "1,404 x 1,472", "-10.3%"],
        ["Multiple Lenses", "1,592 x 1,592", "1,416 x 1,436", "-19.8%"],
        ["Fiber", "1,560 x 1,528", "1,516 x 1,476", "-6.1%"],
        ["Package Misalignment", "2,020 x 2,048", "1,724 x 1,748", "-27.2%"],
        ["Extraneous Polymer", "1,576 x 1,524", "1,436 x 1,432", "-14.4%"],
        ["Wet Package", "1,552 x 1,540", "1,568 x 1,528", "0.2%"],
        ["Missing Lens", "1,544 x 1,524", "1,576 x 1,656", "10.9%"],
        ["Folded Lens", "1,500 x 1,376 provisional", "1,560 x 1,416", "7.0%"],
        ["Cavity Off Center", "1,704 x 1,564", "1,456 x 1,280", "-30.1%"],
        ["HEMA Fragment", "1,544 x 1,520", "1,352 x 1,388", "-20.0%"],
        ["View Obstructed", "1,496 x 1,296", "1,760 x 1,744", "58.3%, still too narrow for the 1,896 px lens"],
    ],
    widths=[2.0, 1.5, 1.4, 1.2],
    caption="Table 11. Bright-content auto windows against the current canonicals. Lower bound, not final values.",
)

# =====================================================================
# 9. BORDER
# =====================================================================
doc.add_heading("9. The border and the discarded ring", level=1)
p("The old crop had a border assert: if the discarded ring was more than 0.5 percent lit, the frame was flagged "
  "as drift. The fixed-crop engine does not carry that check. On the frozen crops:")
table(
    ["Lit share of the discarded ring", "Pictures", "Share of 6,815"],
    [
        ["Over 0.5%", "462", "6.78%"],
        ["Over 1%", "250", "3.67%"],
        ["Over 5%", "18", "0.26%"],
        ["Maximum", "17.5%", "1 picture"],
    ],
    widths=[2.4, 1.6, 1.6],
    caption="Table 12. Lit content left outside the crop.",
)
p("The maximum is the same View Obstructed frame that loses 25.5 percent of its lens body. The ring check and the "
  "body check agree on the worst case. Restoring the assert as a warning would have put this frame in front of a "
  "person before the other 6,814 were converted.")
figure("fig5_ring.png",
       "Figure 6. The View Obstructed frame with the discarded ring's lit pixels in red. The crop is blue. The lens "
       "body is cut on the left, right and bottom, and the ring is 17.5 percent lit. Both warnings point at the same "
       "frame.", width=6.0)

# =====================================================================
# 10. DECISIONS
# =====================================================================
doc.add_heading("10. Decisions and next steps", level=1)
table(
    ["Item", "Finding", "Decision", "Status"],
    [
        ["Content mask", "Mean gate rejects the dim body; 473 frames cut", "Include the body, grow from bright seeds or sweep a size-only gate", "Open, next experiment"],
        ["View Obstructed window", "1,496 x 1,296 against a 1,896 x 1,389 lens", "Re-derive from the body; 1,920 x 1,750 demonstrated", "Open"],
        ["Border assert", "Missing; 462 frames over 0.5%", "Restore as a warning", "Open"],
        ["50 percent re-crop", "Current crops are pixel-safe, content-unsafe on 473 frames", "Temporary folder, three checks, then decide", "Next"],
        ["Window policy", "B and G tie on bright content", "Decide after the body mask; B is the fixed fallback, G the scalable option", "Deferred"],
        ["Position tags", "Crop removes the frame reference", "Offset feature or context channel for the model", "Design"],
        ["HEMA boxes", "20 of 21 clips", "Annotation review, not a crop fix", "With annotation"],
        ["215 blanks", "Cavity and View Obstructed", "Label definition decision", "With the lead"],
    ],
    widths=[1.45, 2.0, 2.35, 0.95],
    caption="Table 13. Decisions, evidence and status.",
)
p("The plan for the next session:", bold=True)
start_numbered_list()
numbered("Run the body-mask experiment on the 50 percent: region grow at above 1, and a size-only gate sweep at "
         "above 3 with minimum 5,000 and 10,000. Measure the body cut and the box count for each.", "Mask test. ")
numbered("Re-derive the window from the body for every class, starting with View Obstructed. Use the p99 of the "
         "body plus margin, not the bright content.", "Window test. ")
numbered("Re-crop the 50 percent into a temporary folder with the winning mask and windows. Run the three checks. "
         "Look at 10 random frames per class.", "Corrected run. ")
numbered("Only when the corrected run passes the acceptance criteria, convert the remaining half. Do not overwrite "
         "the current crops until then.", "Full run. ")
numbered("Then run the paired training test, current versus corrected, on the same split. The scale consistency "
         "question can only be answered by the model, not by the crop audit.", "Model test. ")
p("Open questions that a person has to answer, not a script:", bold=True)
bullet("Are the 215 blanks, mostly Cavity Off Center and View Obstructed, truly empty frames, or frames where the "
       "lens is too dark to detect? The answer changes whether the mask should recover them or the label definition "
       "should change.")
bullet("Should a View Obstructed frame with a 1,896 px lens get a near-full-frame window, or is the class defined so "
       "that part of the lens is allowed to leave the frame? The current window says the second, the lens-body "
       "check says the first.")
bullet("For position tags, does the model need the frame reference, or is the crop offset in the manifest enough? "
       "The crop cannot do both: remove the border and keep the absolute position.")
bullet("Do the HEMA boxes need correction before the next box count, or is the 20-clip figure accepted as annotation "
       "noise?")

page_break()

# =====================================================================
# APPENDIX A
# =====================================================================
doc.add_heading("Appendix A. Case references", level=1)
p("The three frames used in the figures, with the measurements behind them.", size=9)
table(
    ["Case", "Capture", "Tag", "Lens body box", "Crop", "Cut", "Offset", "Figure"],
    [
        ["A", "2026-10-25 14:43:03, cavity 3", "View Obstructed", "206, 659 to 2,101, 2,047", "526, 342 to 2,021, 1,637", "25.5%", "383 px", "1, 2, 6"],
        ["B", "2026-09-23 09:00:36, cavity 15", "Cavity Off Center", "399, 462 to 798, 1,271", "486, 118 to 2,189, 1,681", "9.7%", "740 px", "3, 4"],
        ["C", "2024-11-01 10:57:43, cavity 15", "Normal", "575, 297 to 1,859, 1,561", "418, 138 to 2,013, 1,721", "0%", "1.6 px", "5"],
    ],
    widths=[0.45, 1.55, 1.2, 1.35, 1.35, 0.5, 0.55, 0.55],
    font_size=8,
    caption="Table A1. Case frames. Coordinates are x, y pairs in the 2,448 x 2,048 source.",
)

doc.add_heading("Appendix B. Glossary", level=1)
lead("Lens body: ", "the connected region at pixel value above 1 that contains the brightest kept blob. It includes "
     "the lens and the lit solution around it. It is the object the crop must contain.")
lead("Content box: ", "the union of the bright components kept by the detector at above 3, size at least 500, mean "
     "at least 15 (retry 13). The window is centred on this box.")
lead("Mean gate: ", "the minimum average pixel value of a kept component. It is the gate that rejects the dim body.")
lead("Guard: ", "the 45 px expansion applied when the content box does not fit the class window. It protects kept "
     "content, not rejected content.")
lead("Ring: ", "the part of the source picture outside the crop window. A lit ring means content was left outside.")
lead("Cut share: ", "the share of the lens-body component that falls outside the crop window.")
lead("Box containment: ", "every annotation box for a picture lies inside the crop. It is necessary, not sufficient.")
lead("Fixed-size crop: ", "one per-class canonical window, the same output size for every picture in the class.")
lead("Content-relative crop: ", "content box plus a margin, with the output size varying with the lens.")

doc.add_heading("Appendix C. Method notes", level=1)
p("Detection. Threshold above 3; 4-connected components; size at least 500; mean at least 15; retry mean 13; one "
  "union box; window centred on the union; clamp; 45 px expansion if content does not fit; blank fallback frame "
  "centred.")
p("Lens-body audit. Bright seed from the largest kept blob; component at above 1 containing the seed; outside count "
  "against the window from the run manifest; 4-connectivity; 6 workers; 6,815 pictures in 197 seconds.")
p("Box audit. Rotated-box corner union per label; per-box containment against the window; 119,292 boxes over "
  "10,032 pictures; 4,974 pictures in the 50 percent sample.")
p("Pixel audit. Saved-file checksum against the recorded pixel checksum for all 6,815; source-slice re-read and "
  "exact comparison for 350 random crops.")
p("Populations. The 6,562 lens-body figures are non-blank pictures with a measured body. The 4,974 box figures are "
  "pictures with at least one box. The 6,815 figures are the full 50 percent conversion. The View Obstructed 28 "
  "are frames with a measurable body; most of that class is blank.")
p("Limitation. The above-1 component is a proxy for the lens body. It can include the solution or merge with a "
  "neighbouring object, which makes the cut share conservative in some frames. The three visual cases confirm the "
  "extremes; the middle of the distribution has not been looked at frame by frame.")
p("The one Bubble frame in the over-10 percent group is the clearest example of the proxy. It has 13.3 percent of "
  "its above-1 region outside the crop, but only 139 pixels (0.01 percent) of its above-2 body. The cut is the dim "
  "halo, not the lens. Read the over-10 percent group as three View Obstructed frames plus this one conservative "
  "flag.")

doc.save(OUT)
print("wrote", OUT)
