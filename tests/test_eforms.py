"""Biểu mẫu điền sẵn (Mẫu 1–4, 6–9): cú pháp, ô tự lấy, quyền, điền, xuất Word, phiên bản."""

from __future__ import annotations

import datetime as dt
import io

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from docx import Document as WordDocument

from apps.core.models import AuditEvent, CaseStatus, ContributorRole, PublicationMode
from apps.eforms import markup, services
from apps.eforms.fields import auto_values
from apps.eforms.models import EFORM_CODES, EFormFill, EFormVersion
from apps.eforms.word import build_docx
from tests.factories import AdminFactory, ContributorFactory, PublicationCaseFactory

# ---------------------------------------------------------------------------
# Cú pháp
# ---------------------------------------------------------------------------


def test_placeholders_labels_and_long_flag():
    specs = markup.extract_fields(
        ["A {{ten_tac_pham}} B {{so_phieu|Số phiếu}} {{y_kien|Ý kiến|dai}} {{so_phieu}}"],
        {"ten_tac_pham": "Tên tác phẩm"},
    )
    assert [(s.key, s.label, s.long) for s in specs] == [
        ("ten_tac_pham", "Tên tác phẩm", False),
        ("so_phieu", "Số phiếu", False),
        ("y_kien", "Ý kiến", True),
    ]
    assert markup.extract_fields(["{{gia_ban}}"])[0].label == "Gia ban"


def test_invalid_and_forbidden_placeholders():
    assert markup.invalid_placeholders("x {{Ten Sai}} {{ok}} {{ok|Nhãn}}") == ["{{Ten Sai}}"]
    assert markup.forbidden_keys("{{so_cccd|CCCD}} {{ten}}") == ["so_cccd"]


def test_segments_fill_bold_and_blank():
    segs = markup.segments("**Tên:** {{a}} và {{b}}", {"a": "Sách X"})
    assert [(s.text, s.bold, s.kind) for s in segs] == [
        ("Tên:", True, "text"),
        (" ", False, "text"),
        ("Sách X", False, "value"),
        (" và ", False, "text"),
        (markup.BLANK, False, "blank"),
    ]


def test_parse_body_blocks_and_table_with_labelled_placeholder():
    body = (
        "# Căn giữa\n## Mục\n- Gạch\n_Nghiêng_\n[ký]\nĐoạn\n"
        "| A | B |\n| {{x|Nhãn có | không}} | 2<br>3 |\n\nSau bảng"
    )
    blocks = markup.parse_body(body, {})
    kinds = [b.kind for b in blocks]
    assert kinds == ["center", "heading", "bullet", "italic", "sign", "para", "table", "para"]
    table = blocks[6]
    assert len(table.rows) == 2 and len(table.rows[1]) == 2
    assert len(table.rows[1][1]) == 2  # ô có <br> thành 2 dòng


def test_split_cells_ignores_pipes_inside_braces():
    assert markup.split_cells("| a | {{k|Nhãn}} | c |") == [" a ", " {{k|Nhãn}} ", " c "]


def test_signatures_rows_columns_and_styles():
    rows = markup.parse_signatures(
        "**Nơi nhận:**\n- Như trên\n---\nGIÁM ĐỐC\n_(Ký)_\n[ký]\nTên\n===\nNGƯỜI NHẬN", {}
    )
    assert len(rows) == 2 and len(rows[0]) == 2 and len(rows[1]) == 1
    assert rows[0][0].align_left is True
    kinds = [k for k, _s in rows[0][1].lines]
    assert kinds == ["bold", "italic", "sign", "normal"]


# ---------------------------------------------------------------------------
# Nội dung ban đầu và ô tự lấy
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_seed_versions_exist_without_cccd_fields():
    assert set(EFormVersion.objects.values_list("code", flat=True)) == {
        c.value for c in EFORM_CODES
    }
    for v in EFormVersion.objects.all():
        for text in v.texts:
            assert markup.invalid_placeholders(text) == []
            assert markup.forbidden_keys(text) == []
        doc = build_docx(markup.build_document(v, {}))
        assert WordDocument(io.BytesIO(doc)).paragraphs


@pytest.mark.django_db
def test_seed_is_idempotent():
    from apps.eforms.seed import seed_versions

    assert seed_versions(EFormVersion, dt.date(2026, 1, 1)) == 0


@pytest.fixture
def case(customer_a, editor_none):
    case = PublicationCaseFactory(
        owner=customer_a,
        title="Giáo trình Quản trị",
        status=CaseStatus.SUBMITTED,
        publication_mode=PublicationMode.LINKED,
        partner_name="Công ty Sách A",
        partner_address="1 Lê Lợi",
        page_count=320,
        book_size="16x24",
        print_quantity=1000,
        decision_number="12/QĐ-NXBKTTPHCM",
        decision_date=dt.date(2026, 5, 4),
        primary_editor=editor_none,
    )
    ContributorFactory(
        case=case,
        full_name="Nguyễn Văn A",
        academic_title="TS.",
        role=ContributorRole.CHIEF_EDITOR,
        affiliation="Khoa Kinh tế",
        position="Trưởng khoa",
        email=customer_a.email,
        address="2 Nguyễn Huệ",
    )
    ContributorFactory(case=case, full_name="Trần Thị B", role=ContributorRole.CO_AUTHOR, order=2)
    return case


@pytest.mark.django_db
def test_auto_values(case):
    v = auto_values(case)
    assert v["ten_tac_pham"] == "Giáo trình Quản trị"
    assert v["tac_gia"] == "TS. Nguyễn Văn A (Chủ biên); Trần Thị B"
    assert v["tac_gia_chinh"] == "TS. Nguyễn Văn A"
    assert v["kho_sach"] == "16x24 cm"
    assert v["so_luong_in"] == "1.000"
    assert v["ngay_quyet_dinh"] == "04/05/2026"
    assert v["han_quyet_dinh"] == "ngày 31 tháng 12 năm 2026"
    assert v["doi_tac_lien_ket"] == "Công ty Sách A"
    assert v["nguoi_dai_dien_dia_chi"] == "2 Nguyễn Huệ"
    assert v["don_vi_de_nghi"] == "Công ty Sách A"
    assert v["bien_tap_vien"]
    assert auto_values(None) == {}


# ---------------------------------------------------------------------------
# Quyền và điền mẫu
# ---------------------------------------------------------------------------


@pytest.mark.django_db
def test_permissions(case, customer_a, customer_b, editor_none):
    assert services.visible_codes(customer_a, case) == ["FORM_1", "FORM_2", "FORM_3"]
    assert services.can_fill_form(customer_a, case, "FORM_2")
    assert not services.can_fill_form(customer_a, case, "FORM_6")
    assert services.visible_codes(customer_b, case) == []
    assert len(services.visible_codes(editor_none, case)) == 8
    assert services.can_fill_form(editor_none, case, "FORM_6")
    case.status = CaseStatus.COMPLETED
    assert not services.can_fill_form(editor_none, case, "FORM_6")
    assert services.can_view_form(editor_none, case, "FORM_6")
    case.status = CaseStatus.REGISTERED
    assert not services.can_fill_form(customer_a, case, "FORM_2")


@pytest.mark.django_db
def test_customer_fills_form_only_overrides_are_stored(client, case, customer_a):
    client.force_login(customer_a)
    url = reverse("eforms:fill", args=[case.pk, "FORM_3"])
    resp = client.get(url)
    assert resp.status_code == 200
    html = resp.content.decode()
    assert "Giáo trình Quản trị" in html and "Tự lấy từ hồ sơ" in html
    data = {s.key: v for s, v in []}
    version = services.current_version("FORM_3")
    values = services.merged_values(case, version)
    for spec in services.field_specs(version):
        data[spec.key] = values.get(spec.key, "")
    data["nha_in"] = "Nhà in B, 3 Hai Bà Trưng"
    data["the_loai"] = "Giáo trình"  # ghi đè ô tự lấy (hồ sơ chưa có thể loại)
    resp = client.post(url, data)
    assert resp.status_code == 302
    fill = EFormFill.objects.get(case=case, code="FORM_3")
    assert fill.values == {"nha_in": "Nhà in B, 3 Hai Bà Trưng", "the_loai": "Giáo trình"}
    assert fill.version == version and fill.updated_by == customer_a
    assert AuditEvent.objects.filter(action="eform.fill_save", object_id=str(case.pk)).exists()

    # Hồ sơ đổi tên thì mẫu tự cập nhật (ô tự lấy không bị "đóng băng")
    case.title = "Tên mới"
    case.save()
    resp = client.get(reverse("eforms:word", args=[case.pk, "FORM_3"]))
    assert resp.status_code == 200
    text = "\n".join(
        c.text
        for t in WordDocument(io.BytesIO(resp.content)).tables
        for r in t.rows
        for c in r.cells
    )
    assert "Tên mới" in text and "Nhà in B" not in text  # nhà in nằm ngoài bảng
    word = WordDocument(io.BytesIO(resp.content))
    assert any("Nhà in B" in p.text for p in word.paragraphs)


@pytest.mark.django_db
def test_save_and_redirect_to_print_or_word(client, case, editor_none):
    client.force_login(editor_none)
    url = reverse("eforms:fill", args=[case.pk, "FORM_6"])
    resp = client.post(url, {"nha_in": "In C", "print": "1"})
    assert resp.status_code == 302 and resp.url.endswith("/in/")
    resp = client.post(url, {"nha_in": "In C", "word": "1"})
    assert resp.url.endswith("/word/")
    page = client.get(reverse("eforms:print", args=[case.pk, "FORM_6"]))
    assert page.status_code == 200
    assert "In C" in page.content.decode() and "window.print()" in page.content.decode()


@pytest.mark.django_db
def test_customer_cannot_open_internal_form_or_post_when_locked(client, case, customer_a):
    client.force_login(customer_a)
    assert client.get(reverse("eforms:fill", args=[case.pk, "FORM_6"])).status_code == 404
    assert client.get(reverse("eforms:fill", args=[case.pk, "FORM_99"])).status_code == 404
    type(case).objects.filter(pk=case.pk).update(status=CaseStatus.REGISTERED)
    url = reverse("eforms:fill", args=[case.pk, "FORM_2"])
    resp = client.get(url)
    assert resp.status_code == 200 and "chỉ xem được" in resp.content.decode()
    assert client.post(url, {"so_tap": "1"}).status_code == 404


@pytest.mark.django_db
def test_other_customer_gets_404(client, case, customer_b):
    client.force_login(customer_b)
    assert client.get(reverse("eforms:fill", args=[case.pk, "FORM_2"])).status_code == 404


@pytest.mark.django_db
def test_panels_on_case_pages(client, case, customer_a, editor_none):
    client.force_login(customer_a)
    html = client.get(reverse("customer:case_detail", args=[case.pk])).content.decode()
    assert "Biểu mẫu điền sẵn" in html
    assert reverse("eforms:fill", args=[case.pk, "FORM_1"]) in html
    assert reverse("eforms:fill", args=[case.pk, "FORM_6"]) not in html
    client.force_login(editor_none)
    html = client.get(
        reverse("backoffice:case_detail", args=[case.pk]) + "?tab=eforms"
    ).content.decode()
    assert reverse("eforms:fill", args=[case.pk, "FORM_9"]) in html
    assert reverse("eforms:library") in html


# ---------------------------------------------------------------------------
# BTV sửa nội dung mẫu → phiên bản mới
# ---------------------------------------------------------------------------


def _version_post(base, **over):
    data = {
        "effective_from": "2026-01-01",
        "orientation": base.orientation,
        "header_left": base.header_left,
        "header_right": base.header_right,
        "place_date": base.place_date,
        "title": base.title,
        "body": base.body,
        "signatures": base.signatures,
        "change_note": "Cập nhật theo Nghị định mới",
    }
    data.update(over)
    return data


@pytest.mark.django_db
def test_library_access(client, customer_a, editor_none):
    client.force_login(editor_none)
    resp = client.get(reverse("eforms:library"))
    assert resp.status_code == 200 and "Mẫu 6" in resp.content.decode()
    client.force_login(customer_a)
    assert client.get(reverse("eforms:library")).status_code == 404
    client.force_login(AdminFactory())
    assert client.get(reverse("eforms:library")).status_code == 404
    client.force_login(AdminFactory(also_editor=True))
    assert client.get(reverse("eforms:library")).status_code == 200


@pytest.mark.django_db
def test_editor_creates_version_and_fill_can_upgrade(client, case, editor_none):
    client.force_login(editor_none)
    # Hồ sơ đã điền theo phiên bản 1
    fill_url = reverse("eforms:fill", args=[case.pk, "FORM_6"])
    client.post(fill_url, {"nha_in": "In D"})
    v1 = services.current_version("FORM_6")

    url = reverse("eforms:version_create", args=["FORM_6"])
    assert client.get(url).status_code == 200
    body = v1.body.replace(
        "Theo đề nghị của Tổng biên tập,", "Căn cứ Luật mới 2026;\nTheo đề nghị của Tổng biên tập,"
    )

    # Xem thử không lưu
    resp = client.post(url, _version_post(v1, body=body, preview="1"))
    assert resp.status_code == 200 and "Căn cứ Luật mới 2026" in resp.content.decode()
    assert EFormVersion.objects.filter(code="FORM_6").count() == 1

    resp = client.post(url, _version_post(v1, body=body))
    assert resp.status_code == 302
    v2 = EFormVersion.objects.get(code="FORM_6", version=2)
    assert v2.created_by == editor_none and services.current_version("FORM_6") == v2
    assert AuditEvent.objects.filter(action="eform.version_create", object_id=str(v2.pk)).exists()

    # Bản đã điền vẫn giữ v1, có thông báo phiên bản mới; chuyển sang thì giữ ô đã điền
    page = client.get(fill_url).content.decode()
    assert "phiên bản 2" in page
    client.post(reverse("eforms:upgrade", args=[case.pk, "FORM_6"]))
    fill = EFormFill.objects.get(case=case, code="FORM_6")
    assert fill.version == v2 and fill.values["nha_in"] == "In D"
    assert AuditEvent.objects.filter(action="eform.fill_upgrade").exists()
    # Gọi lại không đổi gì
    assert services.upgrade_fill(actor=editor_none, case=case, code="FORM_6") == fill

    # Xem bản trống của phiên bản và tải Word
    assert client.get(reverse("eforms:version_print", args=[v2.pk])).status_code == 200
    resp = client.get(reverse("eforms:version_print", args=[v2.pk]) + "?word=1")
    assert resp["Content-Type"].startswith("application/vnd.openxmlformats")


@pytest.mark.django_db
def test_future_effective_date_keeps_current_version(editor_none):
    v1 = services.current_version("FORM_2")
    services.create_version(
        actor=editor_none,
        code="FORM_2",
        data={
            **{f: getattr(v1, f) for f in services.EDITABLE_PARTS},
            "title": v1.title,
            "effective_from": dt.date(2099, 1, 1),
            "change_note": "Sau này",
        },
    )
    assert services.current_version("FORM_2") == v1
    assert services.current_version("FORM_2", on=dt.date(2099, 6, 1)).version == 2


@pytest.mark.django_db
def test_version_validation_errors(client, editor_none):
    client.force_login(editor_none)
    v1 = services.current_version("FORM_1")
    url = reverse("eforms:version_create", args=["FORM_1"])
    resp = client.post(url, _version_post(v1, body=v1.body + "\nSố CCCD: {{so_cccd}}"))
    assert resp.status_code == 200 and "không lưu số CCCD" in resp.content.decode()
    resp = client.post(url, _version_post(v1, body=v1.body + "\n{{Sai Cu Phap}}"))
    assert "Ô điền viết sai" in resp.content.decode()
    resp = client.post(url, _version_post(v1, change_note=""))
    assert resp.status_code == 200
    assert EFormVersion.objects.filter(code="FORM_1").count() == 1
    assert client.get(reverse("eforms:version_create", args=["FORM_5"])).status_code == 404
    with pytest.raises(ValidationError):
        services.create_version(actor=editor_none, code="FORM_5", data={"change_note": "x"})
    with pytest.raises(ValidationError):
        services.create_version(actor=editor_none, code="FORM_1", data={"change_note": " "})


@pytest.mark.django_db
def test_landscape_version_renders(editor_none):
    v1 = services.current_version("FORM_3")
    v = services.create_version(
        actor=editor_none,
        code="FORM_3",
        data={
            **{f: getattr(v1, f) for f in services.EDITABLE_PARTS},
            "orientation": "LANDSCAPE",
            "change_note": "Khổ ngang",
        },
    )
    word = WordDocument(io.BytesIO(build_docx(markup.build_document(v, {}))))
    section = word.sections[0]
    assert section.page_width > section.page_height


@pytest.mark.django_db
def test_save_fill_without_version_raises(case, editor_none):
    EFormVersion.objects.filter(code="FORM_7").delete()
    with pytest.raises(ValidationError):
        services.save_fill(actor=editor_none, case=case, code="FORM_7", cleaned={})
