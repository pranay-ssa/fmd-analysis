"""Build the measurement-comparison docx: size flag (longest side) against the diagonal.

Reader-facing: no internal names, no role attribution, no em dashes. Numbers come from
the verified comparison (blind-checked against the raw records).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
OUT = HERE.parent.parent / "reports/fmnd_study_20261210/FMND_Size_Comparison_20261210.docx"
CHART = HERE / "shift_chart.png"

NAVY = RGBColor(0x1F, 0x4E, 0x79)
GREY = RGBColor(0x55, 0x55, 0x55)
DARK = RGBColor(0x22, 0x22, 0x22)

FROZEN = [("Foreign Matter", 1400, 1618, 218, 15.6, 966, 748),
          ("Fiber", 1303, 1324, 21, 1.6, 91, 70),
          ("Extraneous Polymer", 1013, 1014, 1, 0.1, 4, 3),
          ("HEMA", 337, 337, 0, 0.0, 0, 0),
          ("FM&D combined", 3738, 3947, 209, 5.6, 756, 547)]
AUGMENTED = [("Foreign Matter", 410, 449, 39, 9.5, 421, 382),
             ("Fiber", 540, 556, 16, 3.0, 64, 48),
             ("Extraneous Polymer", 572, 574, 2, 0.3, 6, 4),
             ("HEMA", 944, 944, 0, 0.0, 0, 0),
             ("FM&D combined", 2179, 2222, 43, 2.0, 312, 269)]
TOTAL = [("Foreign Matter", 1810, 2067, 257, 14.2, 1387, 1130),
         ("Fiber", 1843, 1880, 37, 2.0, 155, 118),
         ("Extraneous Polymer", 1585, 1588, 3, 0.2, 10, 7),
         ("HEMA", 1281, 1281, 0, 0.0, 0, 0),
         ("FM&D combined", 5917, 6169, 252, 4.3, 1068, 816)]

HEADERS = ["Tag", "Size flag above", "Diagonal above", "Change", "Change %",
           "Size flag below", "Diagonal below"]


def shade(cell, hex_fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tc_pr.append(shd)


def borders(table, color="BFBFBF", size="4"):
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    el = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), size)
        e.set(qn("w:color"), color)
        el.append(e)
    tbl_pr.append(el)


def cell_text(cell, text, bold=False, color=None, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    run = p.add_run(str(text))
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color or DARK
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def table_block(doc, caption, rows, total_row):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(caption)
    run.font.size = Pt(10.5)
    run.font.bold = True
    run.font.color.rgb = NAVY

    t = doc.add_table(rows=1 + len(rows), cols=7)
    t.alignment = 1  # centre
    t.autofit = False
    widths = [Cm(4.1), Cm(2.6), Cm(2.6), Cm(1.9), Cm(1.8), Cm(2.6), Cm(2.6)]
    borders(t)
    for i, h in enumerate(HEADERS):
        c = t.rows[0].cells[i]
        cell_text(c, h, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF), size=9)
        shade(c, "1F4E79")
    for r, row in enumerate(rows, start=1):
        tag, fa, da, delta, pct, fb, db = row
        vals = [tag, f"{fa:,}", f"{da:,}", f"+{delta:,}" if delta else "0",
                f"+{pct:.1f}%" if pct else "0.0%", f"{fb:,}", f"{db:,}"]
        is_total = row is total_row
        for i, v in enumerate(vals):
            c = t.rows[r].cells[i]
            cell_text(c, v, bold=is_total, size=9,
                      align=WD_ALIGN_PARAGRAPH.LEFT if i == 0 else WD_ALIGN_PARAGRAPH.RIGHT)
            if is_total:
                shade(c, "D9E2F3")
            elif r % 2 == 0:
                shade(c, "F2F5F9")
    for i, w in enumerate(widths):
        for row in t.rows:
            row.cells[i].width = w
    return t


def bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run(text)
    run.font.size = Pt(10)
    run.font.color.rgb = DARK


# ---------------- chart ----------------
tags = ["Foreign Matter", "Fiber", "Extraneous Polymer", "HEMA", "FM&D\ncombined"]
flag = [r[1] for r in TOTAL]
diag = [r[2] for r in TOTAL]
deltas = [r[3] for r in TOTAL]

fig, ax = plt.subplots(figsize=(7.2, 3.3), dpi=220)
x = list(range(len(tags)))
w = 0.38
ax.bar([i - w / 2 for i in x], flag, w, label="Size flag (longest side)", color="#1F4E79")
ax.bar([i + w / 2 for i in x], diag, w, label="Diagonal", color="#ED7D31")
for i, d in enumerate(deltas):
    ax.annotate(f"+{d:,}" if d else "0", (i + w / 2, diag[i]), textcoords="offset points",
                xytext=(0, 3), ha="center", fontsize=8.5, color="#444444")
ax.set_xticks(x)
ax.set_xticklabels(tags, fontsize=8.5)
ax.set_ylabel("Pictures", fontsize=9)
ax.tick_params(axis="y", labelsize=8.5)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.grid(axis="y", alpha=0.25, linewidth=0.6)
ax.legend(frameon=False, fontsize=8.5, loc="upper left")
ax.set_title("Above-threshold pictures by tag, total population", fontsize=10, color="#1F4E79",
             loc="left")
fig.tight_layout()
fig.savefig(CHART, dpi=220)
plt.close(fig)

# ---------------- document ----------------
doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Cm(21.0), Cm(29.7)
section.left_margin = section.right_margin = Cm(2.0)
section.top_margin = Cm(1.8)
section.bottom_margin = Cm(1.8)

style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(10.5)
style.paragraph_format.space_after = Pt(4)

# title
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(2)
r = p.add_run("FM&D size comparison: size flag vs diagonal")
r.font.size = Pt(19)
r.font.bold = True
r.font.color.rgb = NAVY

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(10)
r = p.add_run("How the above-threshold count changes when defect size is measured on the "
              "diagonal instead of the longest side of the box. Four defect tags, the "
              "labelled originals and the augmented copies, measured on the same boxes.")
r.font.size = Pt(10)
r.font.color.rgb = GREY

# result line
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(2)
p.paragraph_format.space_after = Pt(8)
r = p.add_run("Measuring on the diagonal raises the above-threshold count from 5,917 to "
              "6,169 pictures across the dataset (change of 252, 4.3 percent) and lowers "
              "the below-threshold group from 1,068 to 816.")
r.font.size = Pt(11)
r.font.bold = True
r.font.color.rgb = DARK

table_block(doc, "Frozen pictures: 4,494 carry at least one of the four tags", FROZEN, FROZEN[-1])
table_block(doc, "Augmented copies: 2,491 carry at least one of the four tags", AUGMENTED, AUGMENTED[-1])
table_block(doc, "Total pictures: 6,985 carry at least one of the four tags", TOTAL, TOTAL[-1])

# chart (its own page, with its caption)
doc.add_page_break()
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(2)
p.paragraph_format.space_after = Pt(2)
p.paragraph_format.keep_with_next = True
doc.add_picture(str(CHART), width=Cm(16.6))
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = p.add_run("Above-threshold pictures by tag in the total population. The label above each "
              "diagonal bar is the change against the size flag.")
r.font.size = Pt(8.5)
r.font.italic = True
r.font.color.rgb = GREY

# reading points
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(10)
r = p.add_run("How to read it")
r.font.bold = True
r.font.size = Pt(11)
r.font.color.rgb = NAVY

bullet(doc, "The above count rises by 252 pictures across the dataset (4.3 percent), and "
            "the below group falls by the same number, from 1,068 to 816 (23.6 percent "
            "smaller). The frozen population on its own falls from 756 to 547 below "
            "threshold (27.6 percent smaller).")
bullet(doc, "Foreign Matter drives almost the whole shift: 257 more pictures above "
            "(14.2 percent). Fiber adds 37 (2.0 percent), Extraneous Polymer 3 "
            "(0.2 percent), HEMA none.")
bullet(doc, "HEMA and Extraneous Polymer barely move because their defects already sit well "
            "above the threshold. Foreign Matter has pictures near the boundary, where the "
            "longer diagonal decides the class.")
bullet(doc, "The combined change (252) is smaller than the sum of the tag changes (297): a "
            "picture already above through one tag is not counted again when a second tag "
            "crosses.")
bullet(doc, "On the augmented side, four Foreign Matter copies carry the flag but have no "
            "above-threshold box left after editing, which is why the combined shift there "
            "is 43 rather than 47.")

# callout
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(12)
p.paragraph_format.space_after = Pt(2)
r = p.add_run("Summary line")
r.font.bold = True
r.font.size = Pt(11)
r.font.color.rgb = NAVY

t = doc.add_table(rows=1, cols=1)
t.autofit = False
borders(t, color="1F4E79", size="6")
c = t.rows[0].cells[0]
c.width = Cm(17.0)
shade(c, "EAF0F7")
c.text = ""
p = c.paragraphs[0]
r = p.add_run("Measuring on the diagonal instead of the longest side takes the "
              "above-threshold set from 5,917 to 6,169 pictures across the dataset "
              "(change of 252, 4.3 percent) and the below-threshold set from 1,068 to "
              "816. Foreign Matter accounts for almost all of it (change of 257, "
              "14.2 percent); HEMA is unchanged.")
r.font.size = Pt(10.5)
r.font.color.rgb = DARK

# method note
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(14)
r = p.add_run("Method")
r.font.bold = True
r.font.size = Pt(9.5)
r.font.color.rgb = GREY
p = doc.add_paragraph()
r = p.add_run("Populations: 13,778 labelled originals (train, validation, test) and 5,642 "
              "augmented copies (training only). A picture counts once per tag, using the "
              "largest box of that tag on the picture; a picture with no box of the four "
              "tags appears in neither group. Size flag: the existing flag, set when the "
              "longest side of the box exceeds 300 microns (19.60 pixels at 15.337 microns "
              "per pixel). Diagonal: the corner-to-corner length of the same box against "
              "the same 300 microns. The combined row counts each picture once, however "
              "many of the four tags it carries. A picture carrying a standalone class "
              "(P1_MPP, P1_PPM, P1_COC or P2_FOV) carries no other box, per the ruling of "
              "10 December; one Fiber picture leaves the set as a result.")
r.font.size = Pt(8.5)
r.font.color.rgb = GREY

# footer
footer = section.footer.paragraphs[0]
footer.text = ""
footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = footer.add_run("FM&D size comparison - 10 December 2026")
r.font.size = Pt(8)
r.font.color.rgb = GREY

doc.save(str(OUT))
print(f"saved {OUT}")
