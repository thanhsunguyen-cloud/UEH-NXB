"""Form điền mẫu (sinh theo ô trong mẫu) và form soạn phiên bản nội dung mới."""

from __future__ import annotations

from django import forms
from django.utils.translation import gettext_lazy as _

from .models import EFormVersion


def build_fill_form(specs, initial: dict, auto: dict, *, data=None, disabled=False):
    fields = {}
    for spec in specs:
        widget = (
            forms.Textarea(attrs={"rows": 3, "class": "form-control"})
            if spec.long
            else forms.TextInput(attrs={"class": "form-control"})
        )
        help_text = ""
        if spec.key in auto:
            help_text = (
                _("Tự lấy từ hồ sơ: %(v)s") % {"v": auto[spec.key]}
                if auto[spec.key]
                else _("Tự lấy từ hồ sơ (hồ sơ chưa có thông tin này).")
            )
        fields[spec.key] = forms.CharField(
            label=spec.label,
            required=False,
            max_length=4000,
            widget=widget,
            help_text=help_text,
            disabled=disabled,
        )
    form_class = type("EFormFillForm", (forms.Form,), fields)
    return form_class(data=data, initial=initial)


class VersionForm(forms.ModelForm):
    class Meta:
        model = EFormVersion
        fields = [
            "effective_from",
            "orientation",
            "header_left",
            "header_right",
            "place_date",
            "title",
            "body",
            "signatures",
            "change_note",
        ]
        widgets = {
            "effective_from": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "header_left": forms.Textarea(attrs={"rows": 3}),
            "header_right": forms.Textarea(attrs={"rows": 2}),
            "title": forms.Textarea(attrs={"rows": 3}),
            "body": forms.Textarea(attrs={"rows": 24, "class": "font-monospace small"}),
            "signatures": forms.Textarea(attrs={"rows": 8, "class": "font-monospace small"}),
        }
        help_texts = {
            "effective_from": _(
                "Hồ sơ mới điền mẫu từ ngày này sẽ dùng phiên bản mới; bản đã điền giữ phiên bản cũ."
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            css = "form-select" if name == "orientation" else "form-control"
            existing = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{css} {existing}".strip()
        self.fields["change_note"].widget.attrs["placeholder"] = _(
            "Ví dụ: Cập nhật căn cứ theo Nghị định số …/2026/NĐ-CP"
        )
