"""Sinh Giấy đăng ký xuất bản (Mẫu 5) dạng Excel cho nhiều tác phẩm, in A4 khổ ngang.

Bố cục theo mẫu NXB: tiêu đề hai bên, số giấy, kính gửi, bảng 11 cột, nhóm I–X, chữ ký, lưu ý.
Phông Times New Roman (yêu cầu của Cục khi gửi bản mềm).
"""

from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

from apps.core.models import (
    ContributorRole,
    PublicationCase,
    PublicationMode,
    RegisterGroup,
    RegistrationBatch,
)

FONT = "Times New Roman"
THIN = Side(style="thin", color="000000")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
WRAP_LEFT = Alignment(horizontal="left", vertical="top", wrap_text=True)
# Độ rộng cột A–K (đơn vị ký tự Excel) – tổng vừa khổ ngang A4 khi lề 1 cm.
COLUMN_WIDTHS = (5, 28, 22, 14, 10, 16, 34, 8, 8, 20, 17)
HEADERS = (
    "TT",
    "Tên xuất bản phẩm",
    "Tác giả hoặc người biên soạn",
    "Người dịch hoặc người biên dịch",
    "Ngôn ngữ xuất bản",
    "Xuất bản phẩm điện tử (ghi rõ tên địa chỉ website hoặc nhà cung cấp)",
    "Tóm tắt nội dung, chủ đề, đề tài (ghi số xác nhận đã được cấp đối với XBP đăng ký lại)",
    "Số lượng in",
    "Phương thức xuất bản",
    None,
    "Mã số ISBN\n(ghi mã số ISBN đã được cấp đối với XBP đăng ký lại)",
)
NOTES = (
    "Giấy đăng ký xuất bản này sử dụng trong các trường hợp: Đăng ký mới, đăng ký lại khi có sự "
    "thay đổi về thông tin của xuất bản phẩm đã được xác nhận đăng ký;",
    "- Phải sắp xếp thông tin của xuất bản phẩm chính xác theo phân loại và các cột thông tin; "
    "không sai lỗi chính tả;",
    "- Mỗi số thứ tự chỉ đăng ký tương ứng 01 xuất bản phẩm. Nếu xuất bản phẩm có nhiều tập thì "
    "ghi đầy đủ thông tin từng tập cụ thể theo từng số thứ tự;",
    "- Gửi kèm theo bản mềm ghi vào thiết bị lưu trữ hoặc qua E-mail với kiểu chữ Times New Roman "
    "được định dạng Excel.",
)
DEFAULT_AGENCY = "Cục Xuất bản và Thư viện"
DEFAULT_SIGNER_TITLE = "GIÁM ĐỐC (TỔNG GIÁM ĐỐC)"


def register_group(case: PublicationCase) -> str:
    """Nhóm I–X: theo thể loại nếu đã gán, sau đó theo lĩnh vực; mặc định X (Loại khác)."""
    for item in (case.category, case.field):
        if item is not None and getattr(item, "register_group", ""):
            return item.register_group
    return RegisterGroup.G10


def _people(case: PublicationCase, translators: bool) -> str:
    names = []
    for c in case.contributors.all().order_by("order", "id"):
        is_translator = c.role == ContributorRole.TRANSLATOR
        if is_translator != translators:
            continue
        name = f"{c.academic_title} {c.full_name}".strip()
        if c.role == ContributorRole.CHIEF_EDITOR:
            name += " (Chủ biên)"
        elif c.role == ContributorRole.COMPILER:
            name += " (Biên soạn)"
        names.append(name)
    return "; ".join(names)


def case_row(case: PublicationCase) -> list:
    title = case.title + (f": {case.subtitle}" if case.subtitle else "")
    if case.is_reprint and case.edition_number and case.edition_number > 1:
        title += f" (Tái bản lần thứ {case.edition_number - 1})"
    language = case.language or ""
    if case.translated_from:
        language += f" (dịch từ {case.translated_from})"
    summary = case.summary or ""
    if case.is_reprint and case.registration_number:
        summary = f"{summary}\nSố XNĐK đã cấp: {case.registration_number}".strip()
    linked = case.publication_mode == PublicationMode.LINKED
    partner = ", ".join(p for p in (case.partner_name, case.partner_address) if p) if linked else ""
    return [
        None,
        title,
        _people(case, translators=False),
        _people(case, translators=True),
        language,
        case.e_publication or "",
        summary,
        case.print_quantity or "",
        "" if linked else "x",
        partner,
        case.isbn or "",
    ]


def _cell(ws, row, col, value=None, *, bold=False, size=11, align=None, border=False, italic=False):
    c = ws.cell(row=row, column=col, value=value)
    c.font = Font(name=FONT, size=size, bold=bold, italic=italic)
    if align is not None:
        c.alignment = align
    if border:
        c.border = BORDER
    return c


def build_register_workbook(batch: RegistrationBatch, cases=None) -> bytes:
    """Trả về nội dung tệp .xlsx của Giấy đăng ký xuất bản cho các tác phẩm trong lần đăng ký."""
    cases = list(
        cases
        if cases is not None
        else batch.cases.select_related("category", "field").order_by("title")
    )
    wb = Workbook()
    ws = wb.active
    ws.title = "Dang ky xuat ban"
    for i, width in enumerate(COLUMN_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width

    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.merge_cells("A1:D1")
    _cell(ws, 1, 1, "ĐẠI HỌC KINH TẾ TP. HỒ CHÍ MINH", align=center)
    ws.merge_cells("E1:K1")
    _cell(ws, 1, 5, "CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM", bold=True, align=center)
    ws.merge_cells("A2:D2")
    _cell(ws, 2, 1, "NHÀ XUẤT BẢN KINH TẾ TP. HCM", bold=True, align=center)
    ws.merge_cells("E2:K2")
    _cell(ws, 2, 5, "Độc lập - Tự do - Hạnh phúc", bold=True, align=center)
    ws.merge_cells("A3:D3")
    _cell(ws, 3, 1, f"Số: {batch.number}", align=center)
    ws.merge_cells("F3:K3")
    d = batch.issued_on
    _cell(
        ws,
        3,
        6,
        f"TP. Hồ Chí Minh, ngày {d.day:02d} tháng {d.month:02d} năm {d.year}",
        italic=True,
        align=center,
    )
    ws.merge_cells("A4:K4")
    _cell(ws, 4, 1, "GIẤY ĐĂNG KÝ XUẤT BẢN", bold=True, size=14, align=center)
    ws.row_dimensions[4].height = 24
    ws.merge_cells("A5:K5")
    _cell(ws, 5, 1, f"Kính gửi: {batch.agency}", align=center)

    # Tiêu đề bảng: dòng 6–7 (gộp), dòng 8 đánh số cột
    for col, text in enumerate(HEADERS, start=1):
        if text is None:
            continue
        _cell(ws, 6, col, text, bold=True, size=10, align=WRAP_CENTER, border=True)
    for col in range(1, 12):
        if col not in (9, 10):
            ws.merge_cells(start_row=6, start_column=col, end_row=7, end_column=col)
    ws.merge_cells("I6:J6")
    _cell(ws, 7, 9, "Tự xuất bản", bold=True, size=10, align=WRAP_CENTER, border=True)
    _cell(
        ws,
        7,
        10,
        "Liên kết (ghi tên, địa chỉ đối tác liên kết)",
        bold=True,
        size=10,
        align=WRAP_CENTER,
        border=True,
    )
    for col in range(1, 12):
        for r in (6, 7):
            ws.cell(row=r, column=col).border = BORDER
        _cell(ws, 8, col, f"({col})", italic=True, size=10, align=WRAP_CENTER, border=True)
    ws.row_dimensions[6].height = 30
    ws.row_dimensions[7].height = 45

    row = 9
    number = 0
    by_group: dict[str, list[PublicationCase]] = {}
    for case in cases:
        by_group.setdefault(register_group(case), []).append(case)
    for group in RegisterGroup:
        _cell(ws, row, 1, None, border=True)
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=11)
        _cell(ws, row, 2, str(group.label), bold=True, align=WRAP_LEFT, border=True)
        for col in range(3, 12):
            ws.cell(row=row, column=col).border = BORDER
        row += 1
        for case in by_group.get(group.value, []):
            number += 1
            values = case_row(case)
            values[0] = number
            for col, value in enumerate(values, start=1):
                align = WRAP_CENTER if col in (1, 5, 8, 9, 11) else WRAP_LEFT
                _cell(ws, row, col, value, size=11, align=align, border=True)
            row += 1

    # Chữ ký
    row += 1
    ws.merge_cells(start_row=row, start_column=7, end_row=row, end_column=11)
    _cell(ws, row, 7, batch.signer_title, bold=True, align=center)
    ws.merge_cells(start_row=row + 1, start_column=7, end_row=row + 1, end_column=11)
    _cell(ws, row + 1, 7, "(ký tên, đóng dấu)", italic=True, align=center)
    ws.merge_cells(start_row=row + 5, start_column=7, end_row=row + 5, end_column=11)
    _cell(ws, row + 5, 7, batch.signer_name, bold=True, align=center)

    # Lưu ý
    row += 7
    _cell(ws, row, 1, "Lưu ý:", bold=True, italic=True, size=10)
    for note in NOTES:
        row += 1
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=11)
        _cell(ws, row, 1, note, italic=True, size=10, align=WRAP_LEFT)
        ws.row_dimensions[row].height = 28

    # In A4 khổ ngang, vừa 1 trang chiều ngang, lặp tiêu đề bảng ở mỗi trang
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.print_title_rows = "6:8"
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.page_margins.top = ws.page_margins.bottom = 0.5
    ws.print_options.horizontalCentered = True
    ws.oddFooter.center.text = "Trang &P / &N"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
