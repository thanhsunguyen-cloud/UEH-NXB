"""Form của M3 — Tác nghiệp biên tập viên."""

from __future__ import annotations

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from apps.accounts.models import User, UserRole
from apps.core.codes import normalize_isbn
from apps.core.models import (
    CaseNote,
    CaseStatus,
    Category,
    Contributor,
    Document,
    DocumentType,
    Field,
    NoteVisibility,
    PublicationCase,
    PublicationMode,
    ReviewResult,
)

UNASSIGNED = "none"
REGISTRATION_LOCKED_FIELDS = ("isbn", "registration_number", "registration_date")
REGISTRATION_LOCKED_STATUSES = (
    CaseStatus.REGISTERED,
    CaseStatus.DECISION_ISSUED,
    CaseStatus.DEPOSITED,
    CaseStatus.COMPLETED,
    CaseStatus.ARCHIVED,
)


def active_editors():
    from apps.accounts.models import editor_users_q

    return User.objects.filter(editor_users_q(), is_active=True).order_by("full_name", "email")


def _add_bootstrap(form: forms.Form) -> None:
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs.setdefault("class", "form-check-input")
        elif isinstance(widget, forms.Select):
            widget.attrs.setdefault("class", "form-select")
        else:
            widget.attrs.setdefault("class", "form-control")


class BootstrapMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _add_bootstrap(self)


# ---------------------------------------------------------------------------
# 2.1 Danh sách hồ sơ
# ---------------------------------------------------------------------------


class CaseFilterForm(BootstrapMixin, forms.Form):
    q = forms.CharField(
        label=_("Tìm kiếm"),
        required=False,
        widget=forms.TextInput(
            attrs={
                "placeholder": _("ISBN, mã NXB, mã tạm, tên sách, tác giả, email người đại diện")
            }
        ),
    )
    status = forms.ChoiceField(
        label=_("Trạng thái"),
        required=False,
        choices=[("", _("Mọi trạng thái (trừ Nháp)"))] + list(CaseStatus.choices),
    )
    mode = forms.ChoiceField(
        label=_("Hình thức"),
        required=False,
        choices=[("", _("Mọi hình thức"))] + list(PublicationMode.choices),
    )
    category = forms.ModelChoiceField(
        label=_("Thể loại"),
        required=False,
        queryset=Category.objects.order_by("sort_order", "name"),
        empty_label=_("Mọi thể loại"),
    )
    editor = forms.ChoiceField(label=_("BTV phụ trách"), required=False)
    mine = forms.BooleanField(label=_("Của tôi"), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["editor"].choices = [
            ("", _("Mọi BTV")),
            (UNASSIGNED, _("Chưa giao")),
        ] + [(str(u.pk), u.full_name or u.email) for u in active_editors()]


# ---------------------------------------------------------------------------
# 2.3 Tab Tổng quan
# ---------------------------------------------------------------------------


class CaseInfoForm(BootstrapMixin, forms.ModelForm):
    # Cho phép nhập ISBN có dấu gạch nối (ví dụ 978-604-...), chuẩn hóa trong clean_isbn.
    isbn = forms.CharField(label=_("Mã ISBN-13"), required=False, max_length=20)

    class Meta:
        model = PublicationCase
        fields = [
            "title",
            "subtitle",
            "category",
            "field",
            "language",
            "translated_from",
            "edition_number",
            "is_reprint",
            "publication_mode",
            "partner_name",
            "partner_address",
            "print_quantity",
            "e_publication",
            "page_count",
            "book_size",
            "summary",
            "isbn",
            "registration_number",
            "registration_date",
            "decision_number",
            "decision_date",
            "contract_number",
            "contract_date",
            "deposit_date",
        ]
        widgets = {
            "summary": forms.Textarea(attrs={"rows": 3}),
            "registration_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "decision_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "contract_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "deposit_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Sau khi đã đăng ký xuất bản: ISBN và số/ngày xác nhận được khóa, lưu vĩnh viễn.
        if self.instance.pk and self.instance.status in REGISTRATION_LOCKED_STATUSES:
            for name in REGISTRATION_LOCKED_FIELDS:
                self.fields[name].disabled = True
                self.fields[name].help_text = _("Đã khóa sau khi đăng ký xuất bản.")

    def clean_isbn(self):
        if self.fields["isbn"].disabled:
            return self.instance.isbn
        value = self.cleaned_data.get("isbn")
        if not value:
            return None
        try:
            isbn = normalize_isbn(value)
        except ValidationError as exc:
            raise ValidationError(exc.messages) from exc
        duplicate = PublicationCase.objects.filter(isbn=isbn).exclude(pk=self.instance.pk)
        if duplicate.exists():
            raise ValidationError(_("Mã ISBN này đã được dùng cho một hồ sơ khác."))
        return isbn


class AssignEditorForm(BootstrapMixin, forms.Form):
    primary_editor = forms.ModelChoiceField(
        label=_("BTV phụ trách chính"),
        queryset=User.objects.none(),
        required=False,
        empty_label=_("— Chưa giao —"),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["primary_editor"].queryset = active_editors()


class RepresentativeEmailForm(BootstrapMixin, forms.Form):
    """Bổ sung email cho người đại diện được tạo khi chưa có email."""

    email = forms.EmailField(label=_("Email người đại diện"))

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(
                _(
                    "Email này đã có tài khoản. Dùng mục “Đổi người đại diện” để chuyển hồ sơ "
                    "sang tài khoản đó."
                )
            )
        return email


class ChangeOwnerForm(BootstrapMixin, forms.Form):
    email = forms.EmailField(label=_("Email tài khoản khách hàng mới"))
    reason = forms.CharField(
        label=_("Lý do đổi người đại diện"),
        widget=forms.Textarea(attrs={"rows": 2}),
        error_messages={"required": _("Bắt buộc nhập lý do khi đổi người đại diện.")},
    )

    def clean_reason(self):
        reason = (self.cleaned_data.get("reason") or "").strip()
        if not reason:
            raise ValidationError(_("Bắt buộc nhập lý do khi đổi người đại diện."))
        return reason

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        user = User.objects.filter(
            email__iexact=email, role=UserRole.CUSTOMER, is_active=True
        ).first()
        if user is None:
            raise ValidationError(
                _("Không tìm thấy tài khoản khách hàng đang hoạt động với email này.")
            )
        self.new_owner = user
        return email


# ---------------------------------------------------------------------------
# 2.3 Tab Tác giả
# ---------------------------------------------------------------------------


class ContributorForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Contributor
        fields = [
            "full_name",
            "academic_title",
            "role",
            "affiliation",
            "position",
            "email",
            "phone",
            "address",
            "order",
        ]


# ---------------------------------------------------------------------------
# 2.3 Tab Quy trình
# ---------------------------------------------------------------------------


class TransitionForm(forms.Form):
    to_status = forms.ChoiceField(choices=CaseStatus.choices)
    note = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))

    def clean(self):
        cleaned = super().clean()
        note = (cleaned.get("note") or "").strip()
        cleaned["note"] = note
        if cleaned.get("to_status") == CaseStatus.NEED_SUPPLEMENT and not note:
            self.add_error("note", _("Bắt buộc nhập nội dung yêu cầu bổ sung."))
        return cleaned


class ManuscriptReviewForm(BootstrapMixin, forms.Form):
    manuscript = forms.ModelChoiceField(
        label=_("Phiên bản bản thảo được duyệt"),
        queryset=Document.objects.none(),
        error_messages={
            "required": _("Chọn phiên bản bản thảo của hồ sơ này."),
            "invalid_choice": _("Bản thảo không thuộc hồ sơ này."),
        },
    )
    form4 = forms.ModelChoiceField(
        label=_("Mẫu 4 đã ký"),
        queryset=Document.objects.none(),
        error_messages={
            "required": _("Chọn Mẫu 4 đã ký của hồ sơ này."),
            "invalid_choice": _("Mẫu 4 không thuộc hồ sơ này."),
        },
    )
    result = forms.ChoiceField(
        label=_("Kết quả"),
        choices=ReviewResult.choices,
        widget=forms.RadioSelect,
    )
    note = forms.CharField(
        label=_("Ghi chú"), required=False, widget=forms.Textarea(attrs={"rows": 2})
    )
    confirm = forms.BooleanField(
        label=_(
            "Tôi xác nhận Mẫu 4 đúng tên sách, đúng tác giả và đúng phiên bản bản thảo "
            "của hồ sơ này"
        ),
        error_messages={"required": _("Bắt buộc tích ô xác nhận Mẫu 4 đúng hồ sơ.")},
    )

    def __init__(self, *args, case: PublicationCase, **kwargs):
        super().__init__(*args, **kwargs)
        docs = Document.objects.filter(case=case).order_by("-version")
        self.fields["manuscript"].queryset = docs.filter(doc_type=DocumentType.MANUSCRIPT)
        self.fields["manuscript"].label_from_instance = lambda d: (
            f"v{d.version} — {d.original_filename} ({d.uploaded_at:%d/%m/%Y %H:%M})"
        )
        self.fields["form4"].queryset = docs.filter(doc_type=DocumentType.FORM_4)
        self.fields["form4"].label_from_instance = lambda d: (
            f"v{d.version} — {d.original_filename} ({d.uploaded_at:%d/%m/%Y %H:%M})"
        )
        self.fields["result"].widget.attrs["class"] = "form-check-input"


# ---------------------------------------------------------------------------
# 2.3 Tab Ghi chú & trao đổi
# ---------------------------------------------------------------------------


class CaseNoteForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = CaseNote
        fields = ["body", "visibility"]
        widgets = {"body": forms.Textarea(attrs={"rows": 3})}
        labels = {"body": _("Nội dung ghi chú"), "visibility": _("Phạm vi")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["visibility"].initial = NoteVisibility.INTERNAL
        self.fields["visibility"].required = False

    def clean_visibility(self):
        return self.cleaned_data.get("visibility") or NoteVisibility.INTERNAL


# ---------------------------------------------------------------------------
# Quy trình cấp phép – Bước 1: tiếp nhận trực tiếp và phiếu kiểm tra
# ---------------------------------------------------------------------------


class DirectIntakeForm(BootstrapMixin, forms.ModelForm):
    """BTV tạo hồ sơ thay tác giả (nộp giấy, email…).

    Email người đại diện chỉ bắt buộc khi ``settings.CUSTOMER_EMAIL_REQUIRED`` bật (hết thử nghiệm).
    """

    rep_email = forms.EmailField(label=_("Email người đại diện"), required=False)
    rep_full_name = forms.CharField(label=_("Họ tên người đại diện"), max_length=200)
    rep_phone = forms.CharField(label=_("Điện thoại"), max_length=20, required=False)
    rep_organization = forms.CharField(label=_("Đơn vị công tác"), max_length=255, required=False)

    class Meta:
        model = PublicationCase
        fields = [
            "title",
            "subtitle",
            "category",
            "field",
            "language",
            "edition_number",
            "is_reprint",
            "publication_mode",
            "partner_name",
            "partner_address",
            "print_quantity",
            "page_count",
            "book_size",
            "summary",
        ]
        widgets = {"summary": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(is_active=True)
        self.fields["field"].queryset = Field.objects.filter(is_active=True)
        if settings.CUSTOMER_EMAIL_REQUIRED:
            self.fields["rep_email"].required = True
        else:
            self.fields["rep_email"].help_text = _(
                "Không bắt buộc trong giai đoạn thử nghiệm. Để trống thì Portal không gửi thư; "
                "khi có email, bổ sung ở hồ sơ (tab Tổng quan)."
            )

    def clean_rep_email(self):
        email = (self.cleaned_data.get("rep_email") or "").strip().lower()
        if not email:
            return ""
        existing = User.objects.filter(email__iexact=email).first()
        if existing and existing.role != UserRole.CUSTOMER:
            raise ValidationError(
                _("Email này là tài khoản nhân sự, không thể làm người đại diện hồ sơ.")
            )
        return email

    def clean(self):
        data = super().clean()
        if (
            data.get("publication_mode") == PublicationMode.LINKED
            and not (data.get("partner_name") or "").strip()
        ):
            self.add_error("partner_name", _("Hồ sơ liên kết phải có tên đơn vị liên kết."))
        return data


class IntakeChecklistForm(forms.Form):
    """Phiếu kiểm tra tiếp nhận bản thảo (Bước 1) – mỗi mục một ô tích."""

    def __init__(self, *args, case=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.core.process import INTAKE_CHECK_ITEMS, intake_checked

        checked = intake_checked(case) if case is not None else {}
        for item in INTAKE_CHECK_ITEMS:
            self.fields[item.key] = forms.BooleanField(
                label=item.label,
                required=False,
                initial=checked.get(item.key, False),
                widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
            )

    def grouped(self):
        from apps.core.process import INTAKE_CHECK_ITEMS

        groups: dict[str, list] = {}
        for item in INTAKE_CHECK_ITEMS:
            groups.setdefault(item.group, []).append((self[item.key], item.required))
        return list(groups.items())


class RegisterBatchForm(BootstrapMixin, forms.Form):
    """Thông tin chung của Giấy đăng ký xuất bản (Mẫu 5) lập cho nhiều tác phẩm."""

    number = forms.CharField(
        label=_("Số giấy đăng ký"),
        max_length=60,
        widget=forms.TextInput(attrs={"placeholder": "48/ĐKXB-KTTPHCM"}),
    )
    issued_on = forms.DateField(
        label=_("Ngày lập"), widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")
    )
    agency = forms.CharField(label=_("Kính gửi"), max_length=255)
    signer_title = forms.CharField(label=_("Chức danh người ký"), max_length=120)
    signer_name = forms.CharField(label=_("Họ tên người ký"), max_length=120, required=False)
    cases = forms.ModelMultipleChoiceField(
        label=_("Tác phẩm đăng ký"),
        queryset=PublicationCase.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        error_messages={"required": _("Chọn ít nhất một tác phẩm.")},
    )

    def __init__(self, *args, candidates=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cases"].queryset = (
            candidates if candidates is not None else PublicationCase.objects.none()
        )
        self.fields["cases"].widget.attrs.pop("class", None)
