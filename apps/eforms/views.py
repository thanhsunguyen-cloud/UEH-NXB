"""Trang điền mẫu theo hồ sơ, bản in, bản Word và trang BTV soạn phiên bản nội dung mẫu."""

from __future__ import annotations

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views import View

from apps.core.mixins import CaseAccessMixin, EditorRequiredMixin
from apps.core.models import DocumentType

from . import markup, services
from .fields import AUTO_FIELDS, auto_values
from .forms import VersionForm, build_fill_form
from .models import EFORM_CODES, EFormVersion
from .word import build_docx

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
VALID_CODES = {c.value for c in EFORM_CODES}


def _docx_response(document, filename: str) -> HttpResponse:
    resp = HttpResponse(build_docx(document), content_type=DOCX_MIME)
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


def case_back_url(user, case) -> str:
    if getattr(user, "is_editor", False):
        return reverse("backoffice:case_detail", args=[case.pk]) + "?tab=eforms"
    return reverse("customer:case_detail", args=[case.pk]) + "#bieu-mau"


# ---------------------------------------------------------------------------
# Điền mẫu theo hồ sơ
# ---------------------------------------------------------------------------


class CaseFormMixin(CaseAccessMixin):
    def dispatch(self, request, *args, **kwargs):
        if kwargs.get("code") not in VALID_CODES:
            raise Http404
        return super().dispatch(request, *args, **kwargs)

    def setup_form(self):
        code = self.kwargs["code"]
        if not services.can_view_form(self.request.user, self.case, code):
            raise Http404
        self.code = code
        self.fill = services.get_fill(self.case, code)
        self.version = self.fill.version if self.fill else services.current_version(code)
        if self.version is None:
            raise Http404
        self.values = services.merged_values(self.case, self.version, self.fill)


class EFormFillView(CaseFormMixin, View):
    template_name = "eforms/fill.html"

    def get(self, request, case_id, code):
        self.setup_form()
        return self.render_page(self.make_form())

    def post(self, request, case_id, code):
        self.setup_form()
        if not services.can_fill_form(request.user, self.case, code):
            raise Http404
        form = self.make_form(data=request.POST)
        if not form.is_valid():
            return self.render_page(form)
        try:
            services.save_fill(
                actor=request.user,
                case=self.case,
                code=code,
                cleaned=form.cleaned_data,
                request=request,
            )
        except ValidationError as exc:
            for message in exc.messages:
                form.add_error(None, message)
            return self.render_page(form)
        messages.success(request, _("Đã lưu nội dung biểu mẫu."))
        if "print" in request.POST:
            return redirect("eforms:print", case_id=self.case.pk, code=code)
        if "word" in request.POST:
            return redirect("eforms:word", case_id=self.case.pk, code=code)
        return redirect("eforms:fill", case_id=self.case.pk, code=code)

    def make_form(self, data=None):
        specs = services.field_specs(self.version)
        can_fill = services.can_fill_form(self.request.user, self.case, self.code)
        return build_fill_form(
            specs,
            initial={s.key: self.values.get(s.key, "") for s in specs},
            auto=auto_values(self.case),
            data=data,
            disabled=not can_fill,
        )

    def render_page(self, form):
        latest = services.current_version(self.code)
        can_fill = services.can_fill_form(self.request.user, self.case, self.code)
        ctx = {
            "case": self.case,
            "code": self.code,
            "code_label": DocumentType(self.code).label,
            "version": self.version,
            "fill": self.fill,
            "form": form,
            "can_fill": can_fill,
            "newer_version": latest
            if self.fill and latest and latest.pk != self.version.pk
            else None,
            "document": markup.build_document(self.version, self.values),
            "back_url": case_back_url(self.request.user, self.case),
            "auto_keys": set(AUTO_FIELDS),
        }
        return render(self.request, self.template_name, ctx)


class EFormUpgradeView(CaseFormMixin, View):
    def post(self, request, case_id, code):
        self.setup_form()
        if not services.can_fill_form(request.user, self.case, code):
            raise Http404
        services.upgrade_fill(actor=request.user, case=self.case, code=code, request=request)
        messages.success(
            request, _("Đã chuyển sang phiên bản mẫu mới; các ô đã điền được giữ lại.")
        )
        return redirect("eforms:fill", case_id=self.case.pk, code=code)


class EFormPrintView(CaseFormMixin, View):
    def get(self, request, case_id, code):
        self.setup_form()
        return render(
            request,
            "eforms/print.html",
            {
                "document": markup.build_document(self.version, self.values),
                "page_title": f"{DocumentType(code).label} — {self.case.display_code}",
                "back_url": reverse("eforms:fill", args=[self.case.pk, code]),
            },
        )


class EFormWordView(CaseFormMixin, View):
    def get(self, request, case_id, code):
        self.setup_form()
        document = markup.build_document(self.version, self.values)
        return _docx_response(document, services.output_filename(self.case, code, "docx"))


# ---------------------------------------------------------------------------
# BTV quản lý nội dung mẫu
# ---------------------------------------------------------------------------


class EFormLibraryView(EditorRequiredMixin, View):
    def get(self, request):
        items = []
        for code in EFORM_CODES:
            versions = list(EFormVersion.objects.filter(code=code).select_related("created_by"))
            items.append(
                {
                    "code": code.value,
                    "label": code.label,
                    "current": services.current_version(code.value),
                    "versions": versions,
                }
            )
        return render(request, "eforms/library.html", {"items": items})


class EFormVersionCreateView(EditorRequiredMixin, View):
    template_name = "eforms/version_edit.html"

    def get_base(self, code):
        if code not in VALID_CODES:
            raise Http404
        base_pk = self.request.GET.get("tu") or self.request.POST.get("base")
        if base_pk:
            return get_object_or_404(EFormVersion, pk=base_pk, code=code)
        return services.current_version(code)

    def get(self, request, code):
        base = self.get_base(code)
        initial = {}
        if base:
            initial = {f: getattr(base, f) for f in services.EDITABLE_PARTS}
            initial["orientation"] = base.orientation
        initial["change_note"] = ""
        return self.render_page(code, base, VersionForm(initial=initial))

    def post(self, request, code):
        base = self.get_base(code)
        form = VersionForm(request.POST)
        if not form.is_valid():
            return self.render_page(code, base, form)
        if "preview" in request.POST:
            preview = EFormVersion(
                code=code, **{k: form.cleaned_data[k] for k in form.cleaned_data}
            )
            return self.render_page(code, base, form, preview=markup.build_document(preview, {}))
        try:
            version = services.create_version(
                actor=request.user, code=code, data=form.cleaned_data, request=request
            )
        except ValidationError as exc:
            if hasattr(exc, "error_dict"):
                for field, errs in exc.message_dict.items():
                    for err in errs:
                        form.add_error(field if field in form.fields else None, err)
            else:
                for err in exc.messages:
                    form.add_error(None, err)
            return self.render_page(code, base, form)
        messages.success(
            request,
            _("Đã lưu %(v)s, áp dụng từ %(d)s.")
            % {"v": str(version), "d": version.effective_from.strftime("%d/%m/%Y")},
        )
        return redirect("eforms:library")

    def render_page(self, code, base, form, preview=None):
        return render(
            self.request,
            self.template_name,
            {
                "code": code,
                "code_label": DocumentType(code).label,
                "base": base,
                "form": form,
                "preview": preview,
                "auto_fields": [(k, label) for k, (label, _g) in AUTO_FIELDS.items()],
            },
        )


class EFormVersionPrintView(EditorRequiredMixin, View):
    """Xem / in mẫu trống của một phiên bản (không gắn hồ sơ)."""

    def get(self, request, pk):
        version = get_object_or_404(EFormVersion, pk=pk)
        document = markup.build_document(version, {})
        if request.GET.get("word"):
            return _docx_response(document, services.output_filename(None, version.code, "docx"))
        return render(
            request,
            "eforms/print.html",
            {
                "document": document,
                "page_title": str(version),
                "back_url": reverse("eforms:library"),
            },
        )
