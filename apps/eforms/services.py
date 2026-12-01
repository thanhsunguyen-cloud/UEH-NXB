"""Nghiệp vụ biểu mẫu điền sẵn: chọn phiên bản, quyền, lưu giá trị, tạo phiên bản mẫu mới."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max
from django.utils import timezone
from django.utils.translation import gettext as _

from apps.core.audit import log_event
from apps.core.models import DocumentType
from apps.core.permissions import (
    CUSTOMER_UPLOADABLE_STATUSES,
    EDITOR_READONLY_STATUSES,
    can_view_case,
)

from . import markup
from .fields import AUTO_LABELS, auto_values
from .models import CUSTOMER_CODES, EFORM_CODES, EFormFill, EFormVersion

EDITABLE_PARTS = ["header_left", "header_right", "place_date", "title", "body", "signatures"]


# ---------------------------------------------------------------------------
# Phiên bản
# ---------------------------------------------------------------------------


def current_version(code: str, on=None) -> EFormVersion | None:
    """Phiên bản mới nhất đã đến ngày áp dụng; nếu chưa có thì phiên bản sớm nhất."""
    on = on or timezone.localdate()
    qs = EFormVersion.objects.filter(code=code)
    return (
        qs.filter(effective_from__lte=on).order_by("-effective_from", "-version").first()
        or qs.order_by("effective_from", "version").first()
    )


def validate_content(data: dict) -> None:
    errors: dict[str, list[str]] = {}
    for part in EDITABLE_PARTS:
        text = data.get(part) or ""
        bad = markup.invalid_placeholders(text)
        if bad:
            errors.setdefault(part, []).append(
                _("Ô điền viết sai: %(bad)s. Cách viết đúng: {{ten_o}} hoặc {{ten_o|Nhãn}}.")
                % {"bad": ", ".join(bad)}
            )
        forbidden = markup.forbidden_keys(text)
        if forbidden:
            errors.setdefault(part, []).append(
                _(
                    "Portal không lưu số CCCD/CMND: bỏ ô %(keys)s, để dòng chấm “……” "
                    "cho người ký ghi tay."
                )
                % {"keys": ", ".join(forbidden)}
            )
    if errors:
        raise ValidationError(errors)


@transaction.atomic
def create_version(*, actor, code: str, data: dict, request=None) -> EFormVersion:
    if code not in {c.value for c in EFORM_CODES}:
        raise ValidationError(_("Mẫu không hợp lệ."))
    if not (data.get("change_note") or "").strip():
        raise ValidationError({"change_note": _("Ghi lý do hoặc căn cứ sửa đổi.")})
    validate_content(data)
    last = (
        EFormVersion.objects.select_for_update().filter(code=code).aggregate(m=Max("version"))["m"]
        or 0
    )
    previous = current_version(code)
    version = EFormVersion.objects.create(
        code=code,
        version=last + 1,
        effective_from=data.get("effective_from") or timezone.localdate(),
        orientation=data.get("orientation") or "PORTRAIT",
        header_left=data.get("header_left") or "",
        header_right=data.get("header_right") or "",
        place_date=data.get("place_date") or "",
        title=data["title"],
        body=data["body"],
        signatures=data.get("signatures") or "",
        change_note=data["change_note"].strip(),
        created_by=actor,
    )
    log_event(
        actor=actor,
        action="eform.version_create",
        object_type="EFormVersion",
        object_id=str(version.pk),
        data={
            "code": code,
            "version": version.version,
            "previous_version": previous.version if previous else None,
            "effective_from": version.effective_from.isoformat(),
            "change_note": version.change_note,
        },
        request=request,
    )
    return version


# ---------------------------------------------------------------------------
# Quyền
# ---------------------------------------------------------------------------


def can_view_form(user, case, code: str) -> bool:
    if not can_view_case(user, case):
        return False
    if getattr(user, "is_editor", False):
        return True
    return code in CUSTOMER_CODES


def can_fill_form(user, case, code: str) -> bool:
    if not can_view_form(user, case, code):
        return False
    if getattr(user, "is_editor", False):
        return case.status not in EDITOR_READONLY_STATUSES
    return case.owner_id == user.pk and case.status in CUSTOMER_UPLOADABLE_STATUSES


def visible_codes(user, case) -> list[str]:
    return [c.value for c in EFORM_CODES if can_view_form(user, case, c.value)]


# ---------------------------------------------------------------------------
# Bản điền
# ---------------------------------------------------------------------------


def get_fill(case, code: str) -> EFormFill | None:
    return EFormFill.objects.filter(case=case, code=code).select_related("version").first()


def version_for(case, code: str) -> EFormVersion | None:
    fill = get_fill(case, code)
    return fill.version if fill else current_version(code)


def field_specs(version: EFormVersion) -> list[markup.FieldSpec]:
    return markup.extract_fields(version.texts, AUTO_LABELS)


def merged_values(case, version: EFormVersion, fill: EFormFill | None = None) -> dict[str, str]:
    values = auto_values(case)
    if fill is not None:
        values.update({k: str(v) for k, v in (fill.values or {}).items()})
    return values


@transaction.atomic
def save_fill(*, actor, case, code: str, cleaned: dict, request=None) -> EFormFill:
    """Chỉ lưu ô người dùng gõ khác với giá trị tự lấy từ hồ sơ (để hồ sơ đổi thì mẫu tự cập nhật)."""
    fill = EFormFill.objects.select_for_update().filter(case=case, code=code).first()
    version = fill.version if fill else current_version(code)
    if version is None:
        raise ValidationError(_("Mẫu này chưa có nội dung."))
    auto = auto_values(case)
    stored = {}
    for spec in field_specs(version):
        value = (cleaned.get(spec.key) or "").strip()
        if spec.key in auto:
            if value != auto[spec.key]:
                stored[spec.key] = value
        elif value:
            stored[spec.key] = value
    # Giữ giá trị của các ô không có trong phiên bản này (phòng khi đổi phiên bản qua lại).
    if fill is not None:
        keys = {s.key for s in field_specs(version)}
        for k, v in (fill.values or {}).items():
            if k not in keys:
                stored.setdefault(k, v)
    if fill is None:
        fill = EFormFill(case=case, code=code, version=version)
    fill.values = stored
    fill.updated_by = actor
    fill.save()
    log_event(
        actor=actor,
        action="eform.fill_save",
        object_type="PublicationCase",
        object_id=str(case.pk),
        data={"code": code, "version": version.version},
        request=request,
    )
    return fill


@transaction.atomic
def upgrade_fill(*, actor, case, code: str, request=None) -> EFormFill | None:
    fill = EFormFill.objects.select_for_update().filter(case=case, code=code).first()
    latest = current_version(code)
    if fill is None or latest is None or fill.version_id == latest.pk:
        return fill
    old = fill.version.version
    fill.version = latest
    fill.updated_by = actor
    fill.save(update_fields=["version", "updated_by", "updated_at"])
    log_event(
        actor=actor,
        action="eform.fill_upgrade",
        object_type="PublicationCase",
        object_id=str(case.pk),
        data={"code": code, "from_version": old, "to_version": latest.version},
        request=request,
    )
    return fill


def output_filename(case, code: str, ext: str) -> str:
    label = DocumentType(code).label.split(" (")[0].replace(" ", "_")
    ident = (case.display_code if case else "mau_trong") or "ho_so"
    return f"{label}_{ident}.{ext}".replace("/", "-")
