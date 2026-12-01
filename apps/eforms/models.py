"""Biểu mẫu điền sẵn: nội dung mẫu có phiên bản (BTV sửa khi luật đổi) và bản điền theo hồ sơ."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.models import DocumentType, PublicationCase, TimeStampedModel

# Mẫu 5 (Giấy đăng ký xuất bản) đã được Portal lập tự động dạng Excel theo đợt nên không ở đây.
EFORM_CODES = [
    DocumentType.FORM_1,
    DocumentType.FORM_2,
    DocumentType.FORM_3,
    DocumentType.FORM_4,
    DocumentType.FORM_6,
    DocumentType.FORM_7,
    DocumentType.FORM_8,
    DocumentType.FORM_9,
]
EFORM_CHOICES = [(c.value, c.label) for c in EFORM_CODES]
# Tác giả / đại diện tự điền các mẫu này; BTV điền được mọi mẫu.
CUSTOMER_CODES = {DocumentType.FORM_1, DocumentType.FORM_2, DocumentType.FORM_3}

DEFAULT_HEADER_RIGHT = "CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\nĐộc lập - Tự do - Hạnh phúc"


class Orientation(models.TextChoices):
    PORTRAIT = "PORTRAIT", _("Khổ A4 dọc")
    LANDSCAPE = "LANDSCAPE", _("Khổ A4 ngang")


class EFormVersion(TimeStampedModel):
    """Một phiên bản nội dung của một mẫu. Không sửa phiên bản cũ: mỗi lần sửa là phiên bản mới."""

    code = models.CharField(_("Mẫu"), max_length=30, choices=EFORM_CHOICES, db_index=True)
    version = models.PositiveIntegerField(_("Phiên bản"))
    effective_from = models.DateField(_("Ngày áp dụng"), default=timezone.localdate)
    orientation = models.CharField(
        _("Khổ giấy"), max_length=10, choices=Orientation.choices, default=Orientation.PORTRAIT
    )
    header_left = models.TextField(
        _("Góc trái đầu trang (cơ quan, số văn bản)"),
        blank=True,
        help_text=_("Mỗi dòng một dòng; để trống nếu mẫu không có."),
    )
    header_right = models.TextField(
        _("Góc phải đầu trang (quốc hiệu, tiêu ngữ)"), blank=True, default=DEFAULT_HEADER_RIGHT
    )
    place_date = models.CharField(
        _("Địa danh, ngày tháng (dưới quốc hiệu)"), max_length=255, blank=True
    )
    title = models.TextField(_("Tên văn bản"), help_text=_("Dòng đầu là tên chính, in hoa."))
    body = models.TextField(_("Nội dung"))
    signatures = models.TextField(_("Phần ký tên"), blank=True)
    change_note = models.CharField(_("Lý do / căn cứ sửa đổi"), max_length=500)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("Người tạo"),
    )

    class Meta:
        verbose_name = _("Phiên bản nội dung mẫu")
        verbose_name_plural = _("Phiên bản nội dung mẫu")
        ordering = ["code", "-version"]
        constraints = [
            models.UniqueConstraint(fields=["code", "version"], name="uniq_eform_code_version")
        ]

    def __str__(self) -> str:
        return f"{self.get_code_display()} — phiên bản {self.version}"

    @property
    def texts(self) -> list[str]:
        return [
            self.header_left,
            self.header_right,
            self.place_date,
            self.title,
            self.body,
            self.signatures,
        ]


class EFormFill(TimeStampedModel):
    """Bản điền của một mẫu cho một hồ sơ; giữ phiên bản mẫu đã dùng để in lại đúng như cũ."""

    case = models.ForeignKey(
        PublicationCase, on_delete=models.CASCADE, related_name="eforms", verbose_name=_("Hồ sơ")
    )
    code = models.CharField(_("Mẫu"), max_length=30, choices=EFORM_CHOICES)
    version = models.ForeignKey(
        EFormVersion, on_delete=models.PROTECT, related_name="fills", verbose_name=_("Phiên bản")
    )
    values = models.JSONField(_("Giá trị đã điền"), default=dict, blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name=_("Người cập nhật"),
    )

    class Meta:
        verbose_name = _("Bản điền biểu mẫu")
        verbose_name_plural = _("Bản điền biểu mẫu")
        constraints = [
            models.UniqueConstraint(fields=["case", "code"], name="uniq_eform_case_code")
        ]

    def __str__(self) -> str:
        return f"{self.get_code_display()} — {self.case}"
