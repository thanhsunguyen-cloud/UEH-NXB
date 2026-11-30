"""Quy trình cấp phép 6 bước (tài liệu Owner 30/11/2026): bước, phiếu kiểm tra, tiếp nhận trực tiếp."""

from __future__ import annotations

import datetime as dt

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from apps.accounts.models import User, UserRole
from apps.core.models import (
    AuditEvent,
    CaseStatus,
    DocumentType,
    FormAudience,
    FormTemplate,
    IntakeChannel,
    PublicationCase,
    PublicationMode,
    SupplementRequest,
    SupplementStatus,
)
from apps.core.process import current_step, intake_missing, step_tracker, step_work
from apps.core.workflow import change_status
from tests.factories import (
    ContributorFactory,
    DocumentFactory,
    EditorFactory,
    PublicationCaseFactory,
    UserFactory,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def editor():
    return EditorFactory(email="btv.qt@ueh.edu.vn", full_name="BTV Quy trình")


@pytest.fixture
def editor_client(client, editor):
    client.force_login(editor)
    return client


# ---------------------------------------------------------------------------
# Bước của hồ sơ
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "step"),
    [
        (CaseStatus.DRAFT, 1),
        (CaseStatus.SUBMITTED, 1),
        (CaseStatus.ACCEPTED, 1),
        (CaseStatus.EDITING, 2),
        (CaseStatus.REVISION_REQUIRED, 2),
        (CaseStatus.REVIEW_APPROVED, 3),
        (CaseStatus.REGISTERED, 4),
        (CaseStatus.DECISION_ISSUED, 6),
        (CaseStatus.DEPOSITED, 7),
        (CaseStatus.COMPLETED, 7),
    ],
)
def test_current_step_for_self_publishing(status, step):
    case = PublicationCaseFactory(status=status)
    assert current_step(case) == step


def test_linked_case_needs_contract_step_before_deposit(editor):
    case = PublicationCaseFactory(
        status=CaseStatus.DECISION_ISSUED,
        publication_mode=PublicationMode.LINKED,
        partner_name="Đối tác",
    )
    assert current_step(case) == 5
    assert [s["state"] for s in step_tracker(case)][4] == "current"
    DocumentFactory(case=case, doc_type=DocumentType.FORM_8, uploaded_by=editor)
    case.contract_number = "HĐ-01"
    case.save()
    assert current_step(case) == 6


def test_self_publishing_skips_contract_step():
    case = PublicationCaseFactory(status=CaseStatus.DECISION_ISSUED)
    states = [s["state"] for s in step_tracker(case)]
    assert states[4] == "skip"
    assert states[5] == "current"


def test_step_one_requirements_depend_on_reprint():
    new_book = PublicationCaseFactory(status=CaseStatus.SUBMITTED, is_reprint=False)
    labels = [r.label for r in step_work(new_book).requirements]
    assert any("Biên bản nghiệm thu" in label for label in labels)
    assert not any("Tái bản" in label for label in labels)
    reprint = PublicationCaseFactory(status=CaseStatus.SUBMITTED, is_reprint=True)
    labels = [r.label for r in step_work(reprint).requirements]
    assert any("Tái bản" in label for label in labels)
    assert step_work(PublicationCaseFactory(status=CaseStatus.COMPLETED)) is None


# ---------------------------------------------------------------------------
# Phiếu kiểm tra tiếp nhận
# ---------------------------------------------------------------------------


def test_intake_checklist_saved_logged_and_unlocks_accept(editor_client, editor):
    case = PublicationCaseFactory(status=CaseStatus.SUBMITTED)
    url = reverse("backoffice:intake_checklist", args=[case.pk])
    editor_client.post(url, {"info_author": "on", "toc": "on"})
    case.refresh_from_db()
    assert case.intake_checklist["items"]["toc"] is True
    assert intake_missing(case)
    assert AuditEvent.objects.filter(case=case, action="case.intake_check").exists()

    with pytest.raises(Exception, match="Phiếu kiểm tra"):
        change_status(case, CaseStatus.ACCEPTED, editor)

    required = [
        "info_author",
        "info_title",
        "preface",
        "toc",
        "body",
        "references",
        "fmt_font",
        "fmt_spacing",
        "fmt_align",
        "fmt_page",
    ]
    editor_client.post(url, {key: "on" for key in required})
    case.refresh_from_db()
    assert intake_missing(case) == []
    change_status(case, CaseStatus.ACCEPTED, editor)
    case.refresh_from_db()
    assert case.status == CaseStatus.ACCEPTED

    # Sau khi tiếp nhận không sửa phiếu được nữa.
    editor_client.post(url, {})
    case.refresh_from_db()
    assert case.intake_checklist["items"]["toc"] is True


def test_workflow_tab_shows_checklist_and_step_panel(editor_client):
    case = PublicationCaseFactory(status=CaseStatus.SUBMITTED)
    html = editor_client.get(reverse("backoffice:case_detail", args=[case.pk])).content.decode()
    assert 'id="intake-checklist"' in html
    assert "Việc cần làm – Bước 1: Tiếp nhận bản thảo" in html
    assert "Phông Times New Roman" in html


def test_customer_cannot_post_checklist(client, customer_a):
    case = PublicationCaseFactory(owner=customer_a, status=CaseStatus.SUBMITTED)
    client.force_login(customer_a)
    r = client.post(reverse("backoffice:intake_checklist", args=[case.pk]), {"toc": "on"})
    assert r.status_code == 404


# ---------------------------------------------------------------------------
# Tiếp nhận trực tiếp
# ---------------------------------------------------------------------------


def _intake_data(**overrides):
    data = {
        "rep_email": "TacGia.Moi@example.com",
        "rep_full_name": "Tác giả Mới",
        "rep_phone": "0900000000",
        "rep_organization": "Trường X",
        "title": "Giáo trình nộp giấy",
        "language": "Tiếng Việt",
        "edition_number": 1,
        "publication_mode": PublicationMode.SELF,
    }
    data.update(overrides)
    return data


def test_direct_intake_creates_account_case_and_sends_email(editor_client, editor, mailoutbox):
    r = editor_client.post(reverse("backoffice:intake_create"), _intake_data())
    owner = User.objects.get(email="tacgia.moi@example.com")
    assert owner.role == UserRole.CUSTOMER
    assert not owner.has_usable_password()
    case = PublicationCase.objects.get(owner=owner)
    assert r.status_code == 302 and str(case.pk) in r["Location"]
    assert case.intake_channel == IntakeChannel.DIRECT
    assert case.primary_editor == editor
    assert case.status == CaseStatus.DRAFT
    assert AuditEvent.objects.filter(case=case, action="case.create_direct").exists()
    assert len(mailoutbox) == 1 and "Giáo trình nộp giấy" in mailoutbox[0].body

    # Hồ sơ trực tiếp đang nhập hiện ở danh sách và hàng đợi.
    assert "Giáo trình nộp giấy" in editor_client.get(reverse("backoffice:home")).content.decode()
    queue = editor_client.get(reverse("backoffice:queue")).content.decode()
    assert "Tiếp nhận trực tiếp – đang nhập hồ sơ" in queue

    # BTV nộp thay tác giả khi đủ giấy tờ.
    for t in (DocumentType.MANUSCRIPT, DocumentType.FORM_2, DocumentType.FORM_3):
        DocumentFactory(case=case, doc_type=t, uploaded_by=editor)
    ContributorFactory(case=case)
    editor_client.post(
        reverse("backoffice:case_transition", args=[case.pk]),
        {"to_status": CaseStatus.SUBMITTED, "note": "Nhận hồ sơ giấy"},
    )
    case.refresh_from_db()
    assert case.status == CaseStatus.SUBMITTED


def test_direct_intake_reuses_customer_and_rejects_staff_email(editor_client):
    existing = UserFactory(email="cu@example.com", role=UserRole.CUSTOMER)
    editor_client.post(
        reverse("backoffice:intake_create"), _intake_data(rep_email="cu@example.com")
    )
    from apps.core.models import PublicationCase

    assert PublicationCase.objects.filter(owner=existing).count() == 1
    EditorFactory(email="btv2@ueh.edu.vn")
    r = editor_client.post(
        reverse("backoffice:intake_create"), _intake_data(rep_email="btv2@ueh.edu.vn")
    )
    assert r.status_code == 400
    assert "tài khoản nhân sự" in r.content.decode()
    r = editor_client.post(
        reverse("backoffice:intake_create"),
        _intake_data(rep_email="lk@example.com", publication_mode=PublicationMode.LINKED),
    )
    assert r.status_code == 400


def test_direct_intake_page_requires_editor(client, customer_a):
    client.force_login(customer_a)
    assert client.get(reverse("backoffice:intake_create")).status_code == 404


def test_editor_resubmit_on_behalf_resolves_supplements(editor_client, editor, customer_a):
    case = PublicationCaseFactory(owner=customer_a, status=CaseStatus.SUBMITTED)
    for t in (DocumentType.MANUSCRIPT, DocumentType.FORM_2, DocumentType.FORM_3):
        DocumentFactory(case=case, doc_type=t, uploaded_by=customer_a)
    ContributorFactory(case=case)
    editor_client.post(
        reverse("backoffice:case_transition", args=[case.pk]),
        {"to_status": CaseStatus.NEED_SUPPLEMENT, "note": "Thiếu chữ ký Mẫu 3"},
    )
    editor_client.post(
        reverse("backoffice:case_transition", args=[case.pk]),
        {"to_status": CaseStatus.SUBMITTED, "note": "Khách gửi bản ký qua email"},
    )
    case.refresh_from_db()
    assert case.status == CaseStatus.SUBMITTED
    assert SupplementRequest.objects.get(case=case).status == SupplementStatus.RESOLVED


# ---------------------------------------------------------------------------
# Biểu mẫu nội bộ / công khai
# ---------------------------------------------------------------------------


def test_internal_forms_hidden_from_public_but_available_to_editors(client, settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)
    admin = UserFactory(role=UserRole.ADMIN, email="qt.admin@ueh.edu.vn")
    UserFactory(role=UserRole.ADMIN, email="qt.admin2@ueh.edu.vn")
    client.force_login(admin)
    r = client.post(
        reverse("administration:template_create"),
        {
            "code": "MAU_4",
            "name": "Mẫu 4 – Phiếu duyệt bản thảo",
            "audience": FormAudience.INTERNAL,
            "version": "1",
            "effective_from": dt.date.today().isoformat(),
            "file": SimpleUploadedFile("mau4.docx", b"PK-mau4"),
            "activate": "on",
        },
    )
    assert r.status_code == 302
    tpl = FormTemplate.objects.get(code="MAU_4")
    assert tpl.audience == FormAudience.INTERNAL
    client.logout()
    assert "Mẫu 4 – Phiếu duyệt bản thảo" not in client.get("/bieu-mau/").content.decode()
    assert client.get(f"/bieu-mau/{tpl.pk}/tai/").status_code == 404
    client.force_login(EditorFactory(email="btv.mau@ueh.edu.vn"))
    r = client.get(f"/bieu-mau/{tpl.pk}/tai/")
    assert r.status_code == 200
    assert b"".join(r.streaming_content) == b"PK-mau4"
    case = PublicationCaseFactory(status=CaseStatus.EDITING)
    html = client.get(reverse("backoffice:case_detail", args=[case.pk])).content.decode()
    assert "Tải Mẫu 4 – Phiếu duyệt bản thảo" in html


def test_customer_detail_shows_process_steps(client, customer_a):
    case = PublicationCaseFactory(owner=customer_a, status=CaseStatus.REGISTERED)
    client.force_login(customer_a)
    html = client.get(reverse("customer:case_detail", args=[case.pk])).content.decode()
    assert "Tiến độ quy trình cấp phép" in html
    assert "Quyết định xuất bản" in html
