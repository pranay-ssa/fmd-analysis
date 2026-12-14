"""Style the Clear-tag docx: heading colours, a shaded callout, banded tables with a
coloured header, centred figures kept with their captions, and a small footer.

Run after docx_create.py, before rendering.
"""
import sys

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

NAVY = "1F3864"
BAND = "F4F7FB"
RULE = "D9D9D9"
BORDER = "BFBFBF"
CALLOUT_FILL = "E8EEF7"

WIDTHS = {
    3: [96, 40, 34],
    5: [56, 22, 31, 31, 30],
}


def shade(el_pr, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    el_pr.append(shd)


def cell_border(cell, edge, size, colour):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(size))
    el.set(qn("w:space"), "0")
    el.set(qn("w:color"), colour)
    borders.append(el)


def table_borders(table, colour=BORDER, size=4):
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(size))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), colour)
        borders.append(el)
    tbl_pr.append(borders)


def cell_margins(table, top=70, bottom=70, left=110, right=110):
    tbl_pr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for edge, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tbl_pr.append(mar)


def set_cell_text(cell, text, *, bold=False, colour=None, size=9.5, align=None, italic=False):
    cell.text = ""
    para = cell.paragraphs[0]
    para.paragraph_format.space_before = Pt(0)
    para.paragraph_format.space_after = Pt(0)
    if align is not None:
        para.alignment = align
    run = para.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.name = "Calibri"
    if colour:
        run.font.color.rgb = RGBColor.from_string(colour)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def style_tables(doc):
    for index, table in enumerate(doc.tables):
        n_cols = len(table.columns)
        table.alignment = WD_TABLE_ALIGNMENT.LEFT
        table_borders(table)
        cell_margins(table)
        widths = WIDTHS.get(n_cols)
        for r_i, row in enumerate(table.rows):
            tr_pr = row._tr.get_or_add_trPr()
            cant = OxmlElement("w:cantSplit")
            tr_pr.append(cant)
            if r_i == 0:
                tr_pr.append(OxmlElement("w:tblHeader"))
            last_row = r_i == len(table.rows) - 1
            for c_i, cell in enumerate(row.cells):
                if widths:
                    cell.width = Mm(widths[c_i])
                text = cell.text
                align = WD_ALIGN_PARAGRAPH.LEFT if c_i == 0 else WD_ALIGN_PARAGRAPH.RIGHT
                if r_i == 0:
                    set_cell_text(cell, text, bold=True, colour="FFFFFF", size=9)
                    shade(cell._tc.get_or_add_tcPr(), NAVY)
                else:
                    is_total = last_row and n_cols == 5
                    muted = text in ("Not measured", "Not applicable")
                    set_cell_text(cell, text, bold=is_total, size=9.5, align=align,
                                  colour="7F7F7F" if muted else None, italic=muted)
                    if r_i % 2 == 0:
                        shade(cell._tc.get_or_add_tcPr(), BAND)
            if not last_row:
                for cell in row.cells:
                    for para in cell.paragraphs:
                        para.paragraph_format.keep_with_next = True


def heading_styles(doc):
    h1 = doc.styles["Heading 1"]
    h1.font.name = "Calibri"
    h1.font.size = Pt(19)
    h1.font.bold = True
    h1.font.color.rgb = RGBColor.from_string(NAVY)
    h1.paragraph_format.space_after = Pt(2)

    h2 = doc.styles["Heading 2"]
    h2.font.name = "Calibri"
    h2.font.size = Pt(12.5)
    h2.font.bold = True
    h2.font.color.rgb = RGBColor.from_string(NAVY)
    h2.paragraph_format.space_before = Pt(14)
    h2.paragraph_format.space_after = Pt(4)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.12


def style_callout(doc):
    for para in doc.paragraphs:
        if para.style.name != "Callout":
            continue
        p_pr = para._p.get_or_add_pPr()
        shade(p_pr, CALLOUT_FILL)
        borders = OxmlElement("w:pBdr")
        left = OxmlElement("w:left")
        left.set(qn("w:val"), "single")
        left.set(qn("w:sz"), "24")
        left.set(qn("w:space"), "8")
        left.set(qn("w:color"), NAVY)
        borders.append(left)
        p_pr.append(borders)
        para.paragraph_format.space_before = Pt(8)
        para.paragraph_format.space_after = Pt(10)
        para.paragraph_format.left_indent = Mm(3)
        for run in para.runs:
            run.bold = False


def figures(doc):
    for para in doc.paragraphs:
        if para._p.findall(".//" + qn("w:drawing")):
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.space_before = Pt(6)
            para.paragraph_format.space_after = Pt(2)
            para.paragraph_format.keep_with_next = True
        if para.style.name == "FigureNote":
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.space_after = Pt(10)


def footer(doc):
    for section in doc.sections:
        for para in section.footer.paragraphs:
            for run in para.runs:
                run.font.size = Pt(8)
                run.font.name = "Calibri"
                run.font.color.rgb = RGBColor.from_string("7F7F7F")


def main(path):
    doc = Document(path)
    heading_styles(doc)
    style_callout(doc)
    style_tables(doc)
    figures(doc)
    footer(doc)
    doc.save(path)
    print("styled", path, "| tables", len(doc.tables))


if __name__ == "__main__":
    main(sys.argv[1])
