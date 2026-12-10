"""Truy vấn và nghiệp vụ phụ trợ của M3 (không tạo model, không đổi trạng thái trực tiếp)."""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal

from django.db.models import Exists, F, Max, OuterRef, Q, QuerySet, Subquery
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.core.models import (
    CaseStatus,
    Document,
    DocumentType,
    IntakeChannel,
    ManuscriptReview,
    PublicationCase,
    StatusHistory,
    SupplementRequest,
    SupplementStatus,
)
from apps.core.workflow import TRANSITIONS, allowed_transitions

from .forms import UNASSIGNED

# Nhãn nút chuyển trạng thái cho BTV (gói M3 mục 2.4), khóa theo (từ, sang).
TRANSITION_LABELS: dict[tuple[str, str], str] = {
    (CaseStatus.DRAFT, CaseStatus.SUBMITTED): _("Nộp hồ sơ (thay tác giả)"),
    (CaseStatus.NEED_SUPPLEMENT, CaseStatus.SUBMITTED): _(
        "Nộp lại hồ sơ đã bổ sung (thay tác giả)"
    ),
    (CaseStatus.SUBMITTED, CaseStatus.ACCEPTED): _("Tiếp nhận"),
    (CaseStatus.SUBMITTED, CaseStatus.NEED_SUPPLEMENT): _("Yêu cầu bổ sung"),
    (CaseStatus.ACCEPTED, CaseStatus.EDITING): _("Bắt đầu biên tập"),
    (CaseStatus.EDITING, CaseStatus.REVIEW_APPROVED): _("Duyệt – đồng ý xuất bản"),
    (CaseStatus.EDITING, CaseStatus.REVISION_REQUIRED): _("Trả tác giả chỉnh sửa"),
    (CaseStatus.EDITING, CaseStatus.REJECTED): _("Từ chối"),
    (CaseStatus.REVISION_REQUIRED, CaseStatus.EDITING): _("Tiếp tục biên tập"),
    (CaseStatus.REVIEW_APPROVED, CaseStatus.REGISTERED): _("Đã đăng ký xuất bản"),
    (CaseStatus.REGISTERED, CaseStatus.DECISION_ISSUED): _("Đã có quyết định xuất bản"),
    (CaseStatus.DECISION_ISSUED, CaseStatus.DEPOSITED): _("Đã nộp lưu chiểu"),
    (CaseStatus.DEPOSITED, CaseStatus.COMPLETED): _("Hoàn tất"),
    (CaseStatus.COMPLETED, CaseStatus.ARCHIVED): _("Lưu trữ"),
    (CaseStatus.REJECTED, CaseStatus.ARCHIVED): _("Lưu trữ"),
}

# Kết quả duyệt Mẫu 4 -> trạng thái đích được gợi ý.
REVIEW_SUGGESTION = {
    "APPROVED": CaseStatus.REVIEW_APPROVED,
    "REVISION_REQUIRED": CaseStatus.REVISION_REQUIRED,
    "REJECTED": CaseStatus.REJECTED,
}


def transition_label(from_status: str, to_status: str) -> str:
    label = TRANSITION_LABELS.get((from_status, to_status))
    return str(label) if label else str(CaseStatus(to_status).label)


# Ghi chú khi chuyển sang các trạng thái này được gửi cho khách (Portal + email M4).
CUSTOMER_VISIBLE_NOTE_STATUSES = (
    CaseStatus.NEED_SUPPLEMENT,
    CaseStatus.REVISION_REQUIRED,
    CaseStatus.REJECTED,
)


def transition_options(user, case: PublicationCase) -> list[dict]:
    """Danh sách nút chuyển trạng thái kèm các điều kiện còn thiếu (gọi validator của M0)."""
    options = []
    latest = case.reviews.order_by("-confirmed_at", "-id").first()
    suggested = REVIEW_SUGGESTION.get(latest.result) if latest else None
    for to_status in allowed_transitions(user, case):
        rule = TRANSITIONS[(case.status, to_status)]
        missing = [] if to_status == CaseStatus.NEED_SUPPLEMENT else rule.validator(case, "")
        options.append(
            {
                "to_status": to_status,
                "label": transition_label(case.status, to_status),
                "missing": missing,
                "needs_message": to_status == CaseStatus.NEED_SUPPLEMENT,
                "to_customer": to_status in CUSTOMER_VISIBLE_NOTE_STATUSES,
                "suggested": case.status == CaseStatus.EDITING and to_status == suggested,
                "danger": to_status in (CaseStatus.REJECTED, CaseStatus.NEED_SUPPLEMENT),
            }
        )
    return options


# ---------------------------------------------------------------------------
# Danh sách & tìm kiếm
# ---------------------------------------------------------------------------


def base_case_queryset(cases: QuerySet[PublicationCase]) -> QuerySet[PublicationCase]:
    return cases.select_related("owner", "primary_editor", "category")


def filter_cases(cases: QuerySet[PublicationCase], data: dict, user) -> QuerySet[PublicationCase]:
    """Lọc danh sách hồ sơ theo form CaseFilterForm đã hợp lệ (cleaned_data)."""
    qs = base_case_queryset(cases)

    status = data.get("status") or ""
    if status:
        qs = qs.filter(status=status)
    else:
        # Không hiện hồ sơ Nháp của khách trừ khi lọc "Nháp" tường minh.
        qs = qs.exclude(status=CaseStatus.DRAFT, intake_channel=IntakeChannel.ONLINE)

    if data.get("mode"):
        qs = qs.filter(publication_mode=data["mode"])
    if data.get("category"):
        qs = qs.filter(category=data["category"])

    editor = data.get("editor") or ""
    if editor == UNASSIGNED:
        qs = qs.filter(primary_editor__isnull=True)
    elif editor:
        qs = qs.filter(primary_editor_id=editor)

    if data.get("mine"):
        qs = qs.filter(primary_editor=user)

    q = (data.get("q") or "").strip()
    if q:
        compact = re.sub(r"[\s-]+", "", q)
        cond = (
            Q(nxb_code__icontains=q)
            | Q(temp_code__icontains=q)
            | Q(title__icontains=q)
            | Q(owner__email__icontains=q)
            | Q(contributors__full_name__icontains=q)
        )
        if compact:
            cond |= Q(isbn__icontains=compact)
        matched = cases.filter(cond).values("pk")
        qs = qs.filter(pk__in=matched)

    return qs.order_by("-updated_at")


# ---------------------------------------------------------------------------
# Hồ sơ cần xử lý
# ---------------------------------------------------------------------------


def _annotate_queue(qs: QuerySet[PublicationCase]) -> QuerySet[PublicationCase]:
    latest_supplement = SupplementRequest.objects.filter(case=OuterRef("pk")).order_by(
        "-created_at", "-id"
    )
    latest_review = ManuscriptReview.objects.filter(case=OuterRef("pk")).order_by(
        "-confirmed_at", "-id"
    )
    max_manuscript = (
        Document.objects.filter(case=OuterRef("pk"), doc_type=DocumentType.MANUSCRIPT)
        .values("case")
        .annotate(v=Max("version"))
        .values("v")
    )
    return qs.annotate(
        latest_supplement_status=Subquery(latest_supplement.values("status")[:1]),
        had_need_supplement=Exists(
            StatusHistory.objects.filter(case=OuterRef("pk"), to_status=CaseStatus.NEED_SUPPLEMENT)
        ),
        reviewed_version=Subquery(latest_review.values("manuscript__version")[:1]),
        max_manuscript_version=Subquery(max_manuscript[:1]),
    )


QUEUE_PREVIEW = 10


def queue_groups(cases: QuerySet[PublicationCase]) -> list[dict]:
    """Các nhóm việc của trang 'Hồ sơ cần xử lý' (gói M3 mục 2.2)."""
    qs = _annotate_queue(base_case_queryset(cases))
    resupplied = Q(
        status=CaseStatus.SUBMITTED,
        had_need_supplement=True,
        latest_supplement_status=SupplementStatus.RESOLVED,
    )
    definitions = [
        (
            "direct",
            _("Bước 1 · Tiếp nhận trực tiếp – đang nhập hồ sơ"),
            qs.filter(status=CaseStatus.DRAFT, intake_channel=IntakeChannel.DIRECT),
            CaseStatus.DRAFT,
        ),
        (
            "new",
            _("Bước 1 · Mới nộp – chờ kiểm tra, tiếp nhận"),
            qs.filter(status=CaseStatus.SUBMITTED).exclude(resupplied),
            CaseStatus.SUBMITTED,
        ),
        (
            "resupplied",
            _("Bước 1 · Khách đã bổ sung"),
            qs.filter(resupplied),
            CaseStatus.SUBMITTED,
        ),
        (
            "accepted",
            _("Bước 2 · Đã tiếp nhận – chờ giao BTV, bắt đầu biên tập"),
            qs.filter(status=CaseStatus.ACCEPTED),
            CaseStatus.ACCEPTED,
        ),
        (
            "editing",
            _("Bước 2 · Đang biên tập – chờ duyệt Mẫu 4"),
            qs.filter(status=CaseStatus.EDITING),
            CaseStatus.EDITING,
        ),
        (
            "revised",
            _("Bước 2 · Tác giả đã nộp bản thảo sửa"),
            qs.filter(
                status=CaseStatus.REVISION_REQUIRED,
                max_manuscript_version__gt=F("reviewed_version"),
            ),
            CaseStatus.REVISION_REQUIRED,
        ),
        (
            "approved",
            _("Bước 3 · Chờ đăng ký xuất bản"),
            qs.filter(status=CaseStatus.REVIEW_APPROVED),
            CaseStatus.REVIEW_APPROVED,
        ),
        (
            "registered",
            _("Bước 4 · Chờ ra quyết định xuất bản"),
            qs.filter(status=CaseStatus.REGISTERED),
            CaseStatus.REGISTERED,
        ),
        (
            "decision",
            _("Bước 5–6 · Ký hợp đồng, nộp lưu chiểu"),
            qs.filter(status=CaseStatus.DECISION_ISSUED),
            CaseStatus.DECISION_ISSUED,
        ),
    ]
    groups = []
    for key, title, group_qs, status in definitions:
        ordered = group_qs.order_by("updated_at")
        groups.append(
            {
                "key": key,
                "title": title,
                "count": ordered.count(),
                "items": list(ordered[:QUEUE_PREVIEW]),
                "status": status,
            }
        )
    return groups


# ---------------------------------------------------------------------------
# Nhật ký: chuyển giá trị sang dạng JSON được
# ---------------------------------------------------------------------------


def jsonable(value):
    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, date | datetime):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if hasattr(value, "pk"):
        return value.pk
    return str(value)


def snapshot(instance, fields) -> dict:
    return {name: jsonable(getattr(instance, name)) for name in fields}


# ---------------------------------------------------------------------------
# Tiếp nhận trực tiếp: tài khoản người đại diện
# ---------------------------------------------------------------------------


def get_or_create_representative(*, email: str, full_name: str, phone: str, organization: str):
    """Tìm tài khoản khách theo email; chưa có thì tạo (không mật khẩu – tự đặt sau).

    Không có email (giai đoạn thử nghiệm): tạo tài khoản tạm với địa chỉ không nhận thư.
    """
    from apps.accounts.models import User, UserRole, make_placeholder_email

    if email:
        user = User.objects.filter(email__iexact=email).first()
        if user:
            return user, False
    user = User(
        email=email or make_placeholder_email(),
        full_name=full_name,
        phone=phone or "",
        organization=organization or "",
        role=UserRole.CUSTOMER,
    )
    user.set_unusable_password()
    user.save()
    return user, True


def send_representative_welcome(request, user, case) -> None:
    """Báo người đại diện: NXB đã tạo hồ sơ thay; cách đăng nhập để theo dõi."""
    import logging

    if not user.has_real_email:
        return

    from django.core.mail import send_mail

    reset_url = request.build_absolute_uri(reverse("account_reset_password"))
    login_url = request.build_absolute_uri(reverse("accounts:login"))
    body = (
        f"Xin chào {user.full_name},\n\n"
        "Nhà xuất bản Kinh tế thành phố Hồ Chí Minh đã tiếp nhận và tạo hồ sơ xuất bản "
        f"“{case.title}” (mã {case.display_code}) trên Cổng thông tin xuất bản, "
        "với bạn là người đại diện.\n\n"
        "Để theo dõi tiến độ hồ sơ, bạn có thể:\n"
        f"- Đăng nhập bằng tài khoản Google của email này tại: {login_url}\n"
        f"- Hoặc đặt mật khẩu tại: {reset_url}\n\n"
        "Trân trọng,\nNhà xuất bản Kinh tế thành phố Hồ Chí Minh\nEmail: nxbkt@ueh.edu.vn\n"
    )
    try:
        send_mail(
            "[Nhà xuất bản Kinh tế thành phố Hồ Chí Minh] Hồ sơ xuất bản đã được tạo cho bạn",
            body,
            None,
            [user.email],
        )
    except Exception:  # noqa: BLE001 - lỗi email không làm hỏng thao tác tiếp nhận
        logging.getLogger(__name__).exception("Gửi email chào người đại diện thất bại")
