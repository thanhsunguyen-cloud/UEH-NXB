"""Quản trị viên kiêm biên tập viên: một tài khoản làm được cả việc quản trị lẫn việc BTV."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.adapters import get_home_url_for_user
from apps.accounts.models import FinanceAccess, User, UserRole
from apps.administration import services
from apps.backoffice.forms import active_editors
from apps.core.models import AuditEvent, CaseStatus
from apps.core.permissions import (
    can_change_status,
    can_edit_case_info,
    can_view_case,
    can_view_finance,
)
from tests.factories import AdminFactory, EditorFactory, PublicationCaseFactory


@pytest.fixture
def dual_admin(db):
    return AdminFactory(email="nxbkt@ueh.edu.vn", also_editor=True)


@pytest.fixture
def plain_admin(db):
    return AdminFactory(email="quantri@ueh.edu.vn")


@pytest.mark.django_db
def test_is_editor_flag(dual_admin, plain_admin):
    assert dual_admin.is_editor and dual_admin.is_admin_role
    assert not plain_admin.is_editor
    assert EditorFactory().is_editor


@pytest.mark.django_db
def test_also_editor_cleared_for_non_admin():
    editor = EditorFactory(also_editor=True)
    editor.refresh_from_db()
    assert editor.also_editor is False


@pytest.mark.django_db
def test_dual_admin_keeps_finance_access_plain_admin_does_not(dual_admin, plain_admin):
    dual_admin.finance_access = FinanceAccess.MANAGE
    dual_admin.save()
    plain_admin.finance_access = FinanceAccess.MANAGE
    plain_admin.save()
    dual_admin.refresh_from_db()
    plain_admin.refresh_from_db()
    assert dual_admin.finance_access == FinanceAccess.MANAGE
    assert can_view_finance(dual_admin)
    assert plain_admin.finance_access == FinanceAccess.NONE


@pytest.mark.django_db
def test_dual_admin_has_editor_case_permissions(dual_admin, plain_admin):
    case = PublicationCaseFactory(status=CaseStatus.SUBMITTED)
    assert can_view_case(dual_admin, case)
    assert can_edit_case_info(dual_admin, case)
    assert can_change_status(dual_admin, case, CaseStatus.ACCEPTED)
    assert not can_change_status(plain_admin, case, CaseStatus.ACCEPTED)


@pytest.mark.django_db
def test_dual_admin_reaches_backoffice_and_admin(client, dual_admin):
    client.force_login(dual_admin)
    assert client.get(reverse("backoffice:home")).status_code == 200
    assert client.get(reverse("backoffice:queue")).status_code == 200
    assert client.get(reverse("backoffice:intake_create")).status_code == 200
    resp = client.get(reverse("administration:home"))
    assert resp.status_code == 200
    html = resp.content.decode()
    assert reverse("backoffice:intake_create") in html  # menu Nội bộ
    assert "Quản trị" in html


@pytest.mark.django_db
def test_plain_admin_still_blocked_from_backoffice(client, plain_admin):
    client.force_login(plain_admin)
    assert client.get(reverse("backoffice:home")).status_code == 404


@pytest.mark.django_db
def test_home_url_and_editor_lists(dual_admin, plain_admin):
    assert get_home_url_for_user(dual_admin) == "/noi-bo/can-xu-ly/"
    assert get_home_url_for_user(plain_admin) == "/quan-tri/"
    editors = set(active_editors())
    assert dual_admin in editors and plain_admin not in editors


@pytest.mark.django_db
def test_admin_ticks_also_editor_via_form(client):
    actor = AdminFactory(email="admin-a@ueh.edu.vn")
    AdminFactory(email="admin-b@ueh.edu.vn")
    target = AdminFactory(email="nxbkt@ueh.edu.vn")
    client.force_login(actor)
    resp = client.post(
        reverse("administration:user_update", args=[target.pk]),
        {
            "role": UserRole.ADMIN,
            "finance_access": FinanceAccess.MANAGE,
            "also_editor": "on",
            "is_active": "on",
        },
    )
    assert resp.status_code == 302
    target.refresh_from_db()
    assert target.also_editor and target.finance_access == FinanceAccess.MANAGE
    ev = AuditEvent.objects.get(action="user.also_editor_change", object_id=str(target.pk))
    assert ev.data["before"] == {"also_editor": False}
    assert ev.data["after"] == {"also_editor": True}


@pytest.mark.django_db
def test_admin_can_tick_also_editor_on_self(client):
    me = AdminFactory(email="nxbkt@ueh.edu.vn")
    AdminFactory(email="admin-b@ueh.edu.vn")
    client.force_login(me)
    resp = client.post(
        reverse("administration:user_update", args=[me.pk]),
        {
            "role": UserRole.ADMIN,
            "finance_access": FinanceAccess.NONE,
            "also_editor": "on",
            "is_active": "on",
        },
    )
    assert resp.status_code == 302
    me.refresh_from_db()
    assert me.also_editor


@pytest.mark.django_db
def test_also_editor_rejected_for_editor_role(client):
    actor = AdminFactory()
    editor = EditorFactory()
    client.force_login(actor)
    resp = client.post(
        reverse("administration:user_update", args=[editor.pk]),
        {
            "role": UserRole.EDITOR,
            "finance_access": FinanceAccess.NONE,
            "also_editor": "on",
            "is_active": "on",
        },
    )
    assert resp.status_code == 200
    assert "Chỉ Quản trị viên mới chọn được" in resp.content.decode()


@pytest.mark.django_db
def test_create_staff_dual_admin_and_validation():
    actor = AdminFactory()
    user = services.create_staff_user(
        actor=actor,
        email="moi@ueh.edu.vn",
        full_name="Người mới",
        role=UserRole.ADMIN,
        also_editor=True,
        finance_access=FinanceAccess.VIEW,
    )
    assert user.also_editor and user.finance_access == FinanceAccess.VIEW
    from django.core.exceptions import ValidationError

    with pytest.raises(ValidationError):
        services.create_staff_user(
            actor=actor,
            email="btv2@ueh.edu.vn",
            full_name="X",
            role=UserRole.EDITOR,
            also_editor=True,
        )
    with pytest.raises(ValidationError):
        services.create_staff_user(
            actor=actor,
            email="qt2@ueh.edu.vn",
            full_name="X",
            role=UserRole.ADMIN,
            finance_access=FinanceAccess.VIEW,
        )
    assert not User.objects.filter(email__in=["btv2@ueh.edu.vn", "qt2@ueh.edu.vn"]).exists()


@pytest.mark.django_db
def test_create_form_rejects_also_editor_for_editor(client):
    client.force_login(AdminFactory())
    resp = client.post(
        reverse("administration:user_create"),
        {
            "email": "btv9@ueh.edu.vn",
            "full_name": "B",
            "role": UserRole.EDITOR,
            "finance_access": FinanceAccess.NONE,
            "also_editor": "on",
        },
    )
    assert resp.status_code == 200
    assert "Chỉ Quản trị viên mới chọn được" in resp.content.decode()
