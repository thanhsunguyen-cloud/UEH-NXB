"""Thẻ template cho biểu mẫu điền sẵn."""

from django import template

from apps.core.models import DocumentType
from apps.eforms import services
from apps.eforms.markup import is_header_number_line
from apps.eforms.models import EFormFill

register = template.Library()


@register.filter
def ef_is_number(segs) -> bool:
    return is_header_number_line(segs)


@register.inclusion_tag("eforms/_case_panel.html", takes_context=True)
def eform_panel(context, case):
    """Danh sách biểu mẫu điền sẵn của hồ sơ, theo quyền của người đang xem."""
    user = context["request"].user
    fills = {f.code: f for f in EFormFill.objects.filter(case=case).select_related("updated_by")}
    items = [
        {
            "code": code,
            "label": DocumentType(code).label,
            "fill": fills.get(code),
            "can_fill": services.can_fill_form(user, case, code),
        }
        for code in services.visible_codes(user, case)
    ]
    return {"case": case, "items": items, "is_editor": getattr(user, "is_editor", False)}
