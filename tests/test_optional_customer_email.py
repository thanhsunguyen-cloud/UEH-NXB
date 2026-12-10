"""Giai đoạn thử nghiệm: email khách hàng / tác giả không bắt buộc (CUSTOMER_EMAIL_REQUIRED=False)."""

from __future__ import annotations

import pytest
from django.test import override_settings
from django.urls import reverse

from apps.accounts.models import (
    PLACEHOLDER_EMAIL_DOMAIN,
    User,
    UserRole,
    is_placeholder_email,
    make_placeholder_email,
)
from apps.core.models import (
    AuditEvent,
    CaseStatus,
    ContributorRole,
    PublicationCase,
    PublicationMode,
)
from apps.core.process import contributors_missing
from apps.core.workflow import change_status
from apps.notifications.emails import _can_receive
from tests.factories import ContributorFactory, EditorFactory, PublicationCaseFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def editor():
    return EditorFactory()


@pytest.fixture
def editor_client(client, editor):
    client.force_login(editor)
    return client


def _intake(**over):
    data = {
        "rep_email": "",
        "rep_full_name": "Tác giả Không Email",
        "rep_phone": "0900000001",
        "rep_organization": "Trường Y",
        "title": "Sách nộp giấy chưa có email",
        "language": "Tiếng Việt",
        "edition_number": 1,
        "publication_mode": PublicationMode.SELF,
    }
    data.update(over)
    return data


def test_placeholder_helpers():
    email = make_placeholder_email()
    assert email.endswith("@" + PLACEHOLDER_EMAIL_DOMAIN) and is_placeholder_email(email)
    assert not is_placeholder_email("a@example.com") and not is_placeholder_email(None)
    assert make_placeholder_email() != email


def test_intake_without_email_creates_placeholder_owner_and_sends_nothing(
    editor_client, mailoutbox
):
    r = editor_client.post(reverse("backoffice:intake_create"), _intake())
    case = PublicationCase.objects.get(title="Sách nộp giấy chưa có email")
    assert r.status_code == 302
    owner = case.owner
    assert owner.role == UserRole.CUSTOMER and not owner.has_real_email
    assert owner.display_email == "(chưa có email)"
    assert not owner.has_usable_password()
    assert mailoutbox == []
    ev = AuditEvent.objects.get(case=case, action="case.create_direct")
    assert ev.data["owner_without_email"] is True and ev.data["owner"] == ""

    # Hai hồ sơ không email → hai tài khoản tạm khác nhau
    editor_client.post(reverse("backoffice:intake_create"), _intake(title="Sách thứ hai"))
    other = PublicationCase.objects.get(title="Sách thứ hai").owner
    assert other.pk != owner.pk

    # Trang hồ sơ báo chưa có email và có ô bổ sung
    page = editor_client.get(reverse("backoffice:case_detail", args=[case.pk])).content.decode()
    assert "Chưa có email" in page and "rep-email-form" in page
    assert (
        PLACEHOLDER_EMAIL_DOMAIN
        not in editor_client.get(reverse("backoffice:home")).content.decode()
    )


def test_no_notification_mail_to_placeholder_owner(editor, mailoutbox):
    owner = User.objects.create(
        email=make_placeholder_email(), full_name="Khách", role=UserRole.CUSTOMER
    )
    assert not _can_receive(owner, None)
    case = PublicationCaseFactory(owner=owner, status=CaseStatus.SUBMITTED)
    change_status(case, CaseStatus.NEED_SUPPLEMENT, actor=editor, note="Bổ sung giấy tờ")
    assert all(owner.email not in m.to for m in mailoutbox)


def test_add_email_later_sends_welcome(editor_client, mailoutbox):
    editor_client.post(reverse("backoffice:intake_create"), _intake())
    case = PublicationCase.objects.get(title="Sách nộp giấy chưa có email")
    url = reverse("backoffice:case_rep_email", args=[case.pk])

    # Email đã thuộc tài khoản khác → báo dùng "Đổi người đại diện"
    User.objects.create(email="da-co@example.com", full_name="X", role=UserRole.CUSTOMER)
    r = editor_client.post(url, {"email": "da-co@example.com"})
    assert r.status_code == 200 and "Đổi người đại diện" in r.content.decode()

    r = editor_client.post(url, {"email": "Moi.Co@Example.com"})
    assert r.status_code == 302
    case.owner.refresh_from_db()
    assert case.owner.email == "moi.co@example.com" and case.owner.has_real_email
    assert len(mailoutbox) == 1 and mailoutbox[0].to == ["moi.co@example.com"]
    assert AuditEvent.objects.filter(case=case, action="case.owner_email_add").exists()

    # Đã có email thì không đổi nữa qua lối này
    r = editor_client.post(url, {"email": "khac@example.com"})
    assert r.status_code == 302
    case.owner.refresh_from_db()
    assert case.owner.email == "moi.co@example.com"


def test_add_email_blocked_when_case_readonly(editor_client):
    owner = User.objects.create(
        email=make_placeholder_email(), full_name="Khách", role=UserRole.CUSTOMER
    )
    case = PublicationCaseFactory(owner=owner, status=CaseStatus.COMPLETED)
    editor_client.post(
        reverse("backoffice:case_rep_email", args=[case.pk]), {"email": "x@example.com"}
    )
    owner.refresh_from_db()
    assert not owner.has_real_email


def test_author_email_optional_for_dossier_during_trial():
    case = PublicationCaseFactory()
    ContributorFactory(
        case=case,
        role=ContributorRole.AUTHOR,
        full_name="Tác giả A",
        affiliation="Khoa B",
        phone="0901",
        email="",
        address="1 Đường C",
    )
    assert contributors_missing(case) == []
    with override_settings(CUSTOMER_EMAIL_REQUIRED=True):
        assert contributors_missing(case) == ["Tác giả A: thiếu email"]


@override_settings(CUSTOMER_EMAIL_REQUIRED=True)
def test_email_required_again_after_trial(editor_client):
    r = editor_client.post(reverse("backoffice:intake_create"), _intake())
    assert r.status_code == 400
    assert not PublicationCase.objects.filter(title="Sách nộp giấy chưa có email").exists()


def test_password_reset_mail_not_sent_to_placeholder(mailoutbox):
    from apps.accounts.adapters import PortalAccountAdapter

    PortalAccountAdapter().send_mail(
        "account/email/password_reset_key", make_placeholder_email(), {}
    )
    assert mailoutbox == []
