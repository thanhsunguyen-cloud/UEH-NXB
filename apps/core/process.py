"""Quy trình cấp phép xuất bản của NXB Kinh tế TP.HCM (6 bước) – dùng chung cho M2, M3.

Nguồn: tài liệu "Qui trình cấp phép NXB" do Owner cung cấp ngày 30/11/2026.
NXB không làm phát hành: hồ sơ hoàn tất sau khi nộp lưu chiểu.

Module này chỉ MÔ TẢ quy trình (bước, giấy tờ, danh mục kiểm tra) để hiển thị và nhắc việc;
điều kiện bắt buộc khi đổi trạng thái vẫn nằm trong apps.core.workflow.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from apps.core.models import CaseStatus, DocumentType, PublicationCase, PublicationMode


@dataclass(frozen=True)
class Step:
    number: int
    title: str
    customer_title: str
    statuses: tuple[str, ...]


STEPS: tuple[Step, ...] = (
    Step(
        1,
        "Tiếp nhận bản thảo",
        "Nộp hồ sơ",
        (CaseStatus.DRAFT, CaseStatus.SUBMITTED, CaseStatus.NEED_SUPPLEMENT, CaseStatus.ACCEPTED),
    ),
    Step(
        2,
        "Duyệt bản thảo",
        "Biên tập, duyệt bản thảo",
        (CaseStatus.EDITING, CaseStatus.REVISION_REQUIRED, CaseStatus.REJECTED),
    ),
    Step(3, "Đăng ký xuất bản", "Đăng ký xuất bản", (CaseStatus.REVIEW_APPROVED,)),
    Step(4, "Ra quyết định xuất bản", "Quyết định xuất bản", (CaseStatus.REGISTERED,)),
    Step(5, "Ký hợp đồng với tác giả", "Ký hợp đồng", ()),
    Step(6, "Nộp lưu chiểu", "Nộp lưu chiểu", (CaseStatus.DECISION_ISSUED,)),
)

DONE_STATUSES = (CaseStatus.DEPOSITED, CaseStatus.COMPLETED, CaseStatus.ARCHIVED)


def _has_doc(case: PublicationCase, doc_type: str) -> bool:
    return case.documents.filter(doc_type=doc_type).exists()


def contract_done(case: PublicationCase) -> bool:
    """Bước 5 xong khi đã có Mẫu 7 hoặc Mẫu 8 và số hợp đồng (chỉ áp dụng hồ sơ liên kết)."""
    if case.publication_mode != PublicationMode.LINKED:
        return True
    has_contract_doc = _has_doc(case, DocumentType.FORM_7) or _has_doc(case, DocumentType.FORM_8)
    return has_contract_doc and bool(case.contract_number)


def current_step(case: PublicationCase) -> int:
    """Số bước hiện tại (1–6); 7 nghĩa là đã xong toàn bộ quy trình."""
    if case.status in DONE_STATUSES:
        return 7
    if case.status == CaseStatus.DECISION_ISSUED:
        return 6 if contract_done(case) else 5
    for step in STEPS:
        if case.status in step.statuses:
            return step.number
    return 1


def step_tracker(case: PublicationCase, for_customer: bool = False) -> list[dict]:
    """Danh sách 6 bước kèm trạng thái done/current/todo để vẽ thanh tiến độ."""
    now = current_step(case)
    rows = []
    for step in STEPS:
        if case.publication_mode != PublicationMode.LINKED and step.number == 5:
            state = "skip" if now > 4 else "todo"
        elif step.number < now:
            state = "done"
        elif step.number == now:
            state = "current"
        else:
            state = "todo"
        rows.append(
            {
                "number": step.number,
                "title": step.customer_title if for_customer else step.title,
                "state": state,
            }
        )
    return rows


# ---------------------------------------------------------------------------
# Bước 1 – Phiếu kiểm tra tiếp nhận bản thảo
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CheckItem:
    key: str
    label: str
    group: str
    required: bool = True


INTAKE_CHECK_ITEMS: tuple[CheckItem, ...] = (
    CheckItem(
        "info_author",
        "Thông tin tác giả/dịch giả: họ tên, học hàm/học vị, số điện thoại, email",
        "Nội dung bản thảo",
    ),
    CheckItem("info_title", "Tên tác phẩm", "Nội dung bản thảo"),
    CheckItem("preface", "Lời cảm ơn / Lời mở đầu", "Nội dung bản thảo"),
    CheckItem("toc", "Mục lục", "Nội dung bản thảo"),
    CheckItem("body", "Nội dung", "Nội dung bản thảo"),
    CheckItem("appendix", "Phụ lục (nếu có)", "Nội dung bản thảo", required=False),
    CheckItem("references", "Tài liệu tham khảo", "Nội dung bản thảo"),
    CheckItem(
        "glossary",
        "Danh mục từ viết tắt / thuật ngữ chuyên ngành (nếu có)",
        "Nội dung bản thảo",
        required=False,
    ),
    CheckItem("fmt_font", "Phông Times New Roman, cỡ chữ 13 hoặc 14, màu đen", "Định dạng"),
    CheckItem("fmt_spacing", "Giãn dòng (Line spacing) từ 1.2 đến 1.5 lines", "Định dạng"),
    CheckItem("fmt_align", "Canh đều hai lề, lùi đầu dòng mỗi đoạn 1 cm", "Định dạng"),
    CheckItem("fmt_page", "Đánh số trang (góc dưới hoặc giữa trang)", "Định dạng"),
    CheckItem(
        "doc_new_book",
        "Sách mới: Quyết định phê duyệt và ban hành; Biên bản nghiệm thu (nếu có)",
        "Giấy tờ theo trường hợp",
        required=False,
    ),
    CheckItem(
        "doc_reprint",
        "Sách tái bản: xác nhận giữ nguyên, hoặc bản thảo ghi rõ phần sửa đổi/bổ sung",
        "Giấy tờ theo trường hợp",
        required=False,
    ),
)

INTAKE_KEYS = {item.key for item in INTAKE_CHECK_ITEMS}

# Hướng dẫn chuẩn bị bản thảo cho tác giả (hiển thị ở cổng khách hàng)
MANUSCRIPT_GUIDE: tuple[str, ...] = (
    "Bản thảo có đầy đủ: thông tin tác giả/dịch giả (họ tên, học hàm/học vị, số điện thoại, email); "
    "tên tác phẩm; lời cảm ơn/lời mở đầu; mục lục; nội dung; phụ lục (nếu có); tài liệu tham khảo; "
    "danh mục từ viết tắt/thuật ngữ chuyên ngành (nếu có).",
    "Định dạng: phông Times New Roman cỡ 13 hoặc 14, màu đen; giãn dòng 1.2–1.5 lines; "
    "canh đều hai lề, lùi đầu dòng mỗi đoạn 1 cm; đánh số trang ở góc dưới hoặc giữa trang.",
    "Đối tác liên kết không phải tác giả: nộp kèm Giấy ủy quyền của tác giả (Mẫu 1).",
    "Sách mới (nếu có): Quyết định phê duyệt và ban hành; Biên bản nghiệm thu.",
    "Sách tái bản: nếu giữ nguyên, nộp xác nhận không chỉnh sửa so với bản cũ; nếu có sửa đổi, "
    "nộp bản thảo ghi rõ các phần sửa đổi, bổ sung để thẩm định lại.",
    "Kèm Giấy chấp thuận (Mẫu 2) và Đơn đề nghị xin cấp phép (Mẫu 3).",
)


# Hồ sơ tác giả "đầy đủ theo mẫu" (Mẫu 2, Mẫu 3) để quản lý, truy xuất về sau.
# Không lưu số CCCD (ghi tay trên giấy).
AUTHOR_REQUIRED_FIELDS: tuple[tuple[str, str], ...] = (
    ("full_name", "họ tên"),
    ("affiliation", "đơn vị công tác"),
    ("phone", "điện thoại"),
    ("email", "email"),
    ("address", "địa chỉ liên hệ"),
)


def author_required_fields() -> tuple[tuple[str, str], ...]:
    """Thông tin bắt buộc của tác giả; email chỉ bắt buộc khi hết giai đoạn thử nghiệm."""
    from django.conf import settings

    if getattr(settings, "CUSTOMER_EMAIL_REQUIRED", False):
        return AUTHOR_REQUIRED_FIELDS
    return tuple(item for item in AUTHOR_REQUIRED_FIELDS if item[0] != "email")


def contributors_missing(case: PublicationCase) -> list[str]:
    """Mỗi tác giả còn thiếu thông tin nào; rỗng nếu đầy đủ (và có ít nhất 1 tác giả)."""
    people = list(case.contributors.all().order_by("order", "id"))
    if not people:
        return ["Chưa có tác giả nào"]
    result = []
    for person in people:
        lacking = [label for name, label in author_required_fields() if not getattr(person, name)]
        if lacking:
            result.append(f"{person.full_name or 'Tác giả'}: thiếu {', '.join(lacking)}")
    return result


def dossier_items_missing(case: PublicationCase) -> list[str]:
    """Giấy tờ/thông tin còn thiếu (hệ thống tự kiểm), chưa tính bước BTV xác nhận."""
    result: list[str] = []
    if not _has_doc(case, DocumentType.MANUSCRIPT):
        result.append("Bản thảo")
    if not _has_doc(case, DocumentType.FORM_2):
        result.append("Mẫu 2 – Giấy chấp thuận")
    if not _has_doc(case, DocumentType.FORM_3):
        result.append("Mẫu 3 – Đơn đề nghị")
    if case.publication_mode == PublicationMode.LINKED:
        if not _has_doc(case, DocumentType.FORM_1):
            result.append("Mẫu 1 – Giấy ủy quyền (xuất bản liên kết)")
        if not (case.partner_name or "").strip():
            result.append("Tên đơn vị liên kết")
    result.extend(f"Hồ sơ tác giả – {item}" for item in contributors_missing(case))
    lacking = intake_missing(case)
    if lacking:
        result.append(f"Phiếu kiểm tra tiếp nhận bản thảo (còn {len(lacking)} mục chưa đạt)")
    if not case.print_quantity:
        result.append("Số lượng in")
    return result


# Tài liệu thuộc "hồ sơ đăng ký" – thay đổi sau khi BTV xác nhận thì phải xác nhận lại.
DOSSIER_DOC_TYPES = (
    DocumentType.MANUSCRIPT,
    DocumentType.FORM_1,
    DocumentType.FORM_2,
    DocumentType.FORM_3,
    DocumentType.APPROVAL_DECISION,
    DocumentType.ACCEPTANCE_MINUTES,
    DocumentType.REPRINT_NOTE,
)


def dossier_verification_valid(case: PublicationCase) -> bool:
    """BTV đã xác nhận đủ hồ sơ và từ đó tới nay không có tài liệu/tác giả nào thay đổi."""
    at = case.dossier_verified_at
    if not (case.dossier_verified_by_id and at):
        return False
    if case.documents.filter(doc_type__in=DOSSIER_DOC_TYPES, uploaded_at__gt=at).exists():
        return False
    return not case.contributors.filter(updated_at__gt=at).exists()


def dossier_missing(case: PublicationCase) -> list[str]:
    """Hồ sơ còn thiếu gì để được ĐĂNG KÝ XUẤT BẢN (duyệt đăng ký).

    Trước đó (tạo, nộp, tiếp nhận, biên tập) hồ sơ được bổ sung dần, không bị chặn.
    Điều kiện cuối: biên tập viên kiểm tra và xác nhận đủ hồ sơ.
    """
    result = dossier_items_missing(case)
    if not dossier_verification_valid(case):
        if case.dossier_verified_at:
            result.append("BTV xác nhận lại đủ hồ sơ (hồ sơ đã thay đổi sau lần xác nhận trước)")
        else:
            result.append("Biên tập viên kiểm tra và xác nhận đủ hồ sơ")
    return result


def intake_checked(case: PublicationCase) -> dict[str, bool]:
    items = (case.intake_checklist or {}).get("items") or {}
    return {key: bool(items.get(key)) for key in INTAKE_KEYS}


def intake_missing(case: PublicationCase) -> list[str]:
    """Các mục bắt buộc của phiếu kiểm tra tiếp nhận chưa được BTV đánh dấu đạt."""
    checked = intake_checked(case)
    return [item.label for item in INTAKE_CHECK_ITEMS if item.required and not checked[item.key]]


# ---------------------------------------------------------------------------
# Việc cần làm theo từng bước (hiển thị cho BTV)
# ---------------------------------------------------------------------------


@dataclass
class Requirement:
    label: str
    done: bool
    doc_type: str = ""
    form_code: str = ""
    optional: bool = False


@dataclass
class StepWork:
    number: int
    title: str
    requirements: list[Requirement] = field(default_factory=list)
    hints: list[str] = field(default_factory=list)


def step_work(case: PublicationCase) -> StepWork | None:
    """Danh sách việc/giấy tờ của bước hiện tại để BTV làm theo."""
    now = current_step(case)
    if now > 6:
        return None
    step = STEPS[now - 1]
    work = StepWork(number=step.number, title=step.title)
    req = work.requirements
    linked = case.publication_mode == PublicationMode.LINKED
    if now == 1:
        req.append(Requirement("Bản thảo", _has_doc(case, DocumentType.MANUSCRIPT), "MANUSCRIPT"))
        req.append(
            Requirement(
                "Mẫu 2 – Giấy chấp thuận", _has_doc(case, "FORM_2"), "FORM_2", form_code="MAU_2"
            )
        )
        req.append(
            Requirement(
                "Mẫu 3 – Đơn đề nghị xin cấp phép",
                _has_doc(case, "FORM_3"),
                "FORM_3",
                form_code="MAU_3",
            )
        )
        if linked:
            req.append(
                Requirement(
                    "Mẫu 1 – Giấy ủy quyền (đối tác liên kết không phải tác giả)",
                    _has_doc(case, "FORM_1"),
                    "FORM_1",
                    form_code="MAU_1",
                    optional=True,
                )
            )
        if case.is_reprint:
            req.append(
                Requirement(
                    "Tái bản: xác nhận giữ nguyên / bản ghi phần sửa đổi",
                    _has_doc(case, DocumentType.REPRINT_NOTE),
                    DocumentType.REPRINT_NOTE,
                    optional=True,
                )
            )
        else:
            req.append(
                Requirement(
                    "Sách mới: Quyết định phê duyệt và ban hành (nếu có)",
                    _has_doc(case, DocumentType.APPROVAL_DECISION),
                    DocumentType.APPROVAL_DECISION,
                    optional=True,
                )
            )
            req.append(
                Requirement(
                    "Sách mới: Biên bản nghiệm thu (nếu có)",
                    _has_doc(case, DocumentType.ACCEPTANCE_MINUTES),
                    DocumentType.ACCEPTANCE_MINUTES,
                    optional=True,
                )
            )
        req.append(
            Requirement(
                "Hồ sơ tác giả đầy đủ (họ tên, đơn vị, điện thoại, email, địa chỉ)",
                not contributors_missing(case),
            )
        )
        req.append(Requirement("Phiếu kiểm tra tiếp nhận bản thảo", not intake_missing(case)))
        work.hints.append(
            "Được tiếp nhận và bổ sung dần; hồ sơ chỉ cần đủ trước khi đăng ký xuất bản (Bước 3). "
            "Thiếu giấy tờ thì “Yêu cầu bổ sung” hoặc ghi chú cho tác giả."
        )
    elif now == 2:
        req.append(
            Requirement(
                "Mẫu 4 – Phiếu duyệt bản thảo",
                _has_doc(case, DocumentType.FORM_4),
                "FORM_4",
                form_code="MAU_4",
            )
        )
        req.append(Requirement("Xác nhận duyệt theo Mẫu 4 (đúng hồ sơ)", case.reviews.exists()))
        work.hints.append(
            "Kết quả: Duyệt xin cấp phép / Trả tác giả chỉnh sửa, bổ sung / Từ chối "
            "(tranh chấp quyền tác giả hoặc nội dung không phù hợp tôn chỉ, mục đích)."
        )
    elif now == 3:
        req.append(
            Requirement(
                "Mẫu 5 – Giấy đăng ký xuất bản (lập chung nhiều tác phẩm ở trang "
                "“Đăng ký xuất bản (Mẫu 5)”)",
                _has_doc(case, DocumentType.FORM_5),
                "FORM_5",
            )
        )
        missing = dossier_missing(case)
        req.insert(
            0,
            Requirement(
                "Đủ hồ sơ để đăng ký" + (f" – còn thiếu: {'; '.join(missing)}" if missing else ""),
                not missing,
            ),
        )
        req.append(
            Requirement("Giấy chấp thuận của tác giả (Mẫu 2)", _has_doc(case, "FORM_2"), "FORM_2")
        )
        req.append(
            Requirement(
                "Văn bản kết luận thẩm định nội dung (nếu có)",
                _has_doc(case, DocumentType.APPRAISAL_CONCLUSION),
                DocumentType.APPRAISAL_CONCLUSION,
                optional=True,
            )
        )
        req.append(Requirement("Mã ISBN", bool(case.isbn)))
        req.append(
            Requirement(
                "Số và ngày xác nhận đăng ký (Cục Xuất bản, In và Phát hành)",
                bool(case.registration_number and case.registration_date),
            )
        )
        work.hints.append(
            "Nộp hồ sơ trực tuyến qua Cổng dịch vụ công; được chấp thuận thì nhập ISBN, số và "
            "ngày xác nhận đăng ký của tác phẩm ở tab Tổng quan rồi bấm “Đã đăng ký xuất bản”. "
            "Sau bước này ISBN và số xác nhận được khóa, lưu vĩnh viễn cùng hồ sơ."
        )
    elif now == 4:
        req.append(
            Requirement(
                "Mẫu 6 – Quyết định xuất bản",
                _has_doc(case, DocumentType.FORM_6),
                "FORM_6",
                form_code="MAU_6",
            )
        )
        req.append(
            Requirement(
                "Số và ngày quyết định xuất bản",
                bool(case.decision_number and case.decision_date),
            )
        )
        work.hints.append("Ra quyết định xong thì chuyển bản thảo đã duyệt sang nhà in.")
    elif now == 5:
        req.append(
            Requirement(
                "Mẫu 7 – Hợp đồng liên kết xuất bản (2 bên) hoặc Mẫu 8 – Hợp đồng liên kết xuất bản – in",
                _has_doc(case, DocumentType.FORM_7) or _has_doc(case, DocumentType.FORM_8),
                "FORM_7",
                form_code="MAU_7",
            )
        )
        req.append(Requirement("Số và ngày hợp đồng", bool(case.contract_number)))
    elif now == 6:
        req.append(
            Requirement(
                "Mẫu 9 – Tờ khai nộp lưu chiểu (03 bản)",
                _has_doc(case, DocumentType.FORM_9),
                "FORM_9",
                form_code="MAU_9",
            )
        )
        req.append(Requirement("Ngày nộp lưu chiểu", bool(case.deposit_date)))
        work.hints.append("Nộp lưu chiểu sau khi in xong, trước khi phát hành.")
    return work
