"""Xuất văn bản ra Word (.docx) khổ A4, Times New Roman — theo thể thức văn bản hành chính."""

from __future__ import annotations

import io

from docx import Document as WordDocument
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from .markup import Block, Document, Seg, SignColumn, is_header_number_line

FONT = "Times New Roman"
SIZE = 13


def _set_font(run, *, size=SIZE, bold=None, italic=None):
    run.font.name = FONT
    run.font.size = Pt(size)
    rpr = run._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.append(fonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(attr), FONT)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def _para(container, *, align=None, space_after=3, first_indent=None, left_indent=None):
    p = container.add_paragraph()
    fmt = p.paragraph_format
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(space_after)
    fmt.line_spacing = 1.15
    if align is not None:
        p.alignment = align
    if first_indent is not None:
        fmt.first_line_indent = first_indent
    if left_indent is not None:
        fmt.left_indent = left_indent
    return p


def _runs(p, segs: list[Seg], *, bold=False, italic=False, size=SIZE):
    for s in segs:
        _set_font(p.add_run(s.text), size=size, bold=bold or s.bold, italic=italic)


def _no_borders(table):
    tbl_pr = table._element.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tbl_pr.append(borders)


def _grid(table):
    table.style = "Table Grid"


def _set_widths(table, widths_cm: list[float]):
    table.autofit = False
    for col, w in zip(table.columns, widths_cm, strict=False):
        col.width = Cm(w)
    for row in table.rows:
        for cell, w in zip(row.cells, widths_cm, strict=False):
            cell.width = Cm(w)


def _column_widths(rows, cols: int, total_cm: float) -> list[float]:
    weights = []
    for c in range(cols):
        longest = 0
        for row in rows:
            if c < len(row):
                for line in row[c]:
                    longest = max(longest, len("".join(s.text for s in line)))
        weights.append(min(max(longest, 4), 40) + 3)
    total = sum(weights)
    return [total_cm * w / total for w in weights]


def _first_cell_para(cell):
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    return p


def _cell_lines(cell, lines: list[list[Seg]], *, align, bold_all=False, size=SIZE):
    first = True
    for segs in lines:
        p = _first_cell_para(cell) if first else cell.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.alignment = align
        _runs(p, segs, bold=bold_all, size=size)
        first = False


def _header(doc, d: Document, width_cm: float):
    if d.header_left:
        table = doc.add_table(rows=1, cols=2)
        _no_borders(table)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        _set_widths(table, [width_cm * 0.4, width_cm * 0.6])
        left, right = table.rows[0].cells
        first = True
        for segs in d.header_left:
            p = _first_cell_para(left) if first else left.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _runs(p, segs, bold=not is_header_number_line(segs), size=12)
            first = False
        _cell_lines(right, d.header_right, align=WD_ALIGN_PARAGRAPH.CENTER, bold_all=True, size=12)
        if d.place_date:
            p = right.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            _runs(p, d.place_date, italic=True)
    else:
        for segs in d.header_right:
            p = _para(doc, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
            _runs(p, segs, bold=True)
        if d.place_date:
            p = _para(doc, align=WD_ALIGN_PARAGRAPH.RIGHT, space_after=0)
            p.paragraph_format.space_before = Pt(6)
            _runs(p, d.place_date, italic=True)


def _title(doc, d: Document):
    for i, segs in enumerate(d.title):
        p = _para(doc, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
        if i == 0:
            p.paragraph_format.space_before = Pt(14)
        _runs(p, segs, bold=True, size=14 if i == 0 else SIZE)
    _para(doc, space_after=0)


def _body(doc, blocks: list[Block], width_cm: float):
    for b in blocks:
        if b.kind == "table":
            cols = max(len(r) for r in b.rows)
            table = doc.add_table(rows=len(b.rows), cols=cols)
            _grid(table)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            _set_widths(table, _column_widths(b.rows, cols, width_cm))
            for r_i, row in enumerate(b.rows):
                for c_i in range(cols):
                    cell = table.rows[r_i].cells[c_i]
                    lines = row[c_i] if c_i < len(row) else [[]]
                    _cell_lines(
                        cell,
                        lines,
                        align=WD_ALIGN_PARAGRAPH.CENTER if r_i == 0 else WD_ALIGN_PARAGRAPH.LEFT,
                        bold_all=r_i == 0,
                        size=12,
                    )
            _para(doc, space_after=0)
        elif b.kind == "sign":
            _para(doc, space_after=36)
        elif b.kind == "center":
            _runs(_para(doc, align=WD_ALIGN_PARAGRAPH.CENTER), b.segs, bold=True)
        elif b.kind == "heading":
            p = _para(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
            p.paragraph_format.space_before = Pt(4)
            _runs(p, b.segs, bold=True)
        elif b.kind == "bullet":
            p = _para(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_indent=Cm(1))
            _runs(p, [Seg("- "), *b.segs])
        elif b.kind == "italic":
            _runs(_para(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY), b.segs, italic=True)
        else:
            _runs(_para(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_indent=Cm(1)), b.segs)


def _sign_column(cell, col: SignColumn):
    align = WD_ALIGN_PARAGRAPH.LEFT if col.align_left else WD_ALIGN_PARAGRAPH.CENTER
    first = True
    for kind, segs in col.lines:
        p = _first_cell_para(cell) if first else cell.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_after = Pt(0)
        if kind == "sign":
            p.paragraph_format.space_after = Pt(54)
        else:
            _runs(
                p,
                segs,
                bold=kind == "bold",
                italic=kind == "italic",
                size=SIZE if not col.align_left else 11,
            )
        first = False


def _signatures(doc, rows: list[list[SignColumn]], width_cm: float):
    for row in rows:
        cols = row if len(row) > 1 else [SignColumn([]), row[0]]
        table = doc.add_table(rows=1, cols=len(cols))
        _no_borders(table)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        _set_widths(table, [width_cm / len(cols)] * len(cols))
        for cell, col in zip(table.rows[0].cells, cols, strict=True):
            _sign_column(cell, col)
        _para(doc, space_after=6)


def build_docx(d: Document) -> bytes:
    doc = WordDocument()
    section = doc.sections[0]
    if d.landscape:
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width, section.page_height = Cm(29.7), Cm(21.0)
    else:
        section.page_width, section.page_height = Cm(21.0), Cm(29.7)
    section.top_margin = section.bottom_margin = Cm(2)
    section.left_margin, section.right_margin = Cm(3), Cm(2)
    width_cm = (29.7 if d.landscape else 21.0) - 5

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(SIZE)
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)

    _header(doc, d, width_cm)
    _title(doc, d)
    _body(doc, d.body, width_cm)
    _signatures(doc, d.signatures, width_cm)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
