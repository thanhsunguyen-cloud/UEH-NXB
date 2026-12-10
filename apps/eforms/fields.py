"""Các ô tự lấy từ hồ sơ. Ô nào có trong danh sách này thì không cần gõ lại."""

from __future__ import annotations

from collections.abc import Callable

from django.utils import timezone

from apps.core.models import ContributorRole, PublicationCase, PublicationMode

ROLE_ORDER = {
    ContributorRole.CHIEF_EDITOR: 0,
    ContributorRole.AUTHOR: 1,
    ContributorRole.COMPILER: 2,
    ContributorRole.CO_AUTHOR: 3,
    ContributorRole.TRANSLATOR: 4,
}


def _date(d) -> str:
    return d.strftime("%d/%m/%Y") if d else ""


def long_date(d) -> str:
    return f"ngày {d.day:02d} tháng {d.month:02d} năm {d.year}" if d else ""


def _contributors(case):
    return sorted(case.contributors.all(), key=lambda c: (ROLE_ORDER.get(c.role, 9), c.order, c.pk))


def _person(c) -> str:
    return " ".join(p for p in [c.academic_title, c.full_name] if p).strip()


def _authors(case) -> str:
    parts = []
    for c in _contributors(case):
        name = _person(c)
        if c.role == ContributorRole.CHIEF_EDITOR:
            name += " (Chủ biên)"
        elif c.role == ContributorRole.TRANSLATOR:
            name += " (Dịch)"
        parts.append(name)
    return "; ".join(parts)


def _main(case):
    people = _contributors(case)
    return people[0] if people else None


def _representative(case):
    owner_email = (
        (case.owner.email or "").lower() if case.owner_id and case.owner.has_real_email else ""
    )
    for c in case.contributors.all():
        if owner_email and (c.email or "").lower() == owner_email:
            return c
    return _main(case)


def _attr(obj, name) -> str:
    return (getattr(obj, name, "") or "") if obj is not None else ""


def _size(case) -> str:
    size = (case.book_size or "").strip()
    if size and "cm" not in size.lower():
        size += " cm"
    return size


def _deadline(case) -> str:
    year = case.decision_date.year if case.decision_date else timezone.localdate().year
    return f"ngày 31 tháng 12 năm {year}"


Getter = Callable[[PublicationCase], str]

# key -> (nhãn, cách lấy giá trị)
AUTO_FIELDS: dict[str, tuple[str, Getter]] = {
    "ma_ho_so": ("Mã hồ sơ", lambda c: c.display_code or ""),
    "ten_tac_pham": ("Tên tác phẩm", lambda c: c.title),
    "phu_de": ("Phụ đề", lambda c: c.subtitle),
    "tac_gia": ("Tác giả (tất cả)", _authors),
    "tac_gia_chinh": ("Tác giả chính / chủ biên", lambda c: _person(_main(c)) if _main(c) else ""),
    "tac_gia_chinh_chuc_vu": ("Chức vụ tác giả chính", lambda c: _attr(_main(c), "position")),
    "tac_gia_chinh_don_vi": (
        "Đơn vị công tác tác giả chính",
        lambda c: _attr(_main(c), "affiliation"),
    ),
    "tac_gia_chinh_dia_chi": ("Địa chỉ tác giả chính", lambda c: _attr(_main(c), "address")),
    "tac_gia_chinh_dien_thoai": ("Điện thoại tác giả chính", lambda c: _attr(_main(c), "phone")),
    "tac_gia_chinh_email": ("Email tác giả chính", lambda c: _attr(_main(c), "email")),
    "nguoi_dai_dien": (
        "Người đại diện hồ sơ",
        lambda c: (
            (c.owner.full_name if c.owner_id else "") or _attr(_representative(c), "full_name")
        ),
    ),
    "nguoi_dai_dien_chuc_vu": (
        "Chức vụ người đại diện",
        lambda c: _attr(_representative(c), "position"),
    ),
    "nguoi_dai_dien_dien_thoai": (
        "Điện thoại người đại diện",
        lambda c: (c.owner.phone if c.owner_id else "") or _attr(_representative(c), "phone"),
    ),
    "nguoi_dai_dien_email": (
        "Email người đại diện",
        lambda c: c.owner.email if c.owner_id and c.owner.has_real_email else "",
    ),
    "nguoi_dai_dien_dia_chi": (
        "Địa chỉ người đại diện",
        lambda c: _attr(_representative(c), "address"),
    ),
    "don_vi_de_nghi": (
        "Đơn vị / cá nhân đề nghị",
        lambda c: (
            c.partner_name
            or _attr(_representative(c), "affiliation")
            or (c.owner.full_name if c.owner_id else "")
        ),
    ),
    "the_loai": ("Thể loại", lambda c: c.category.name if c.category_id else ""),
    "linh_vuc": ("Lĩnh vực", lambda c: c.field.name if c.field_id else ""),
    "ngon_ngu": ("Ngôn ngữ xuất bản", lambda c: c.language),
    "ngon_ngu_dich": ("Ngôn ngữ dịch (nếu là sách dịch)", lambda c: c.translated_from),
    "so_trang": ("Số trang", lambda c: str(c.page_count) if c.page_count else ""),
    "kho_sach": ("Khổ sách", _size),
    "so_luong_in": (
        "Số lượng in",
        lambda c: f"{c.print_quantity:,}".replace(",", ".") if c.print_quantity else "",
    ),
    "tom_tat": ("Tóm tắt nội dung", lambda c: c.summary),
    "lan_xuat_ban": (
        "Lần xuất bản",
        lambda c: "tái bản" if c.is_reprint else "xuất bản lần thứ nhất",
    ),
    "phuong_thuc_xuat_ban": (
        "Phương thức xuất bản",
        lambda c: "in và điện tử" if c.e_publication else "in",
    ),
    "xb_dien_tu": (
        "Website / nhà cung cấp xuất bản phẩm điện tử",
        lambda c: c.e_publication or "Không",
    ),
    "doi_tac_lien_ket": (
        "Đối tác liên kết",
        lambda c: c.partner_name if c.publication_mode == PublicationMode.LINKED else "Không",
    ),
    "dia_chi_doi_tac": ("Địa chỉ đối tác liên kết", lambda c: c.partner_address),
    "isbn": ("Mã ISBN", lambda c: c.isbn or ""),
    "so_dang_ky": ("Số xác nhận đăng ký xuất bản", lambda c: c.registration_number),
    "ngay_dang_ky": ("Ngày xác nhận đăng ký xuất bản", lambda c: _date(c.registration_date)),
    "so_quyet_dinh": ("Số quyết định xuất bản", lambda c: c.decision_number),
    "ngay_quyet_dinh": ("Ngày quyết định xuất bản", lambda c: _date(c.decision_date)),
    "han_quyet_dinh": ("Hạn thực hiện quyết định xuất bản", _deadline),
    "so_hop_dong": ("Số hợp đồng liên kết", lambda c: c.contract_number),
    "ngay_hop_dong": ("Ngày hợp đồng liên kết", lambda c: _date(c.contract_date)),
    "ngay_nop_luu_chieu": ("Ngày nộp lưu chiểu", lambda c: _date(c.deposit_date)),
    "bien_tap_vien": (
        "Biên tập viên phụ trách",
        lambda c: c.primary_editor.full_name if c.primary_editor_id else "",
    ),
    "ngay_lap": ("Ngày lập văn bản", lambda c: long_date(timezone.localdate())),
    "nam": ("Năm", lambda c: str(timezone.localdate().year)),
}

AUTO_LABELS = {key: label for key, (label, _g) in AUTO_FIELDS.items()}


def auto_values(case: PublicationCase | None) -> dict[str, str]:
    if case is None:
        return {}
    values = {}
    for key, (_label, getter) in AUTO_FIELDS.items():
        try:
            values[key] = str(getter(case) or "").strip()
        except Exception:  # noqa: BLE001 — một ô lỗi không được làm hỏng cả biểu mẫu
            values[key] = ""
    return values
