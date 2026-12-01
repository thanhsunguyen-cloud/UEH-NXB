"""Bản chạy thật dùng kho file tĩnh có danh mục: trang có logo phải mở được sau collectstatic."""

import pytest
from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse

MANIFEST_STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}


@pytest.mark.django_db
def test_pages_render_with_manifest_storage(client, tmp_path):
    with override_settings(STATIC_ROOT=tmp_path, STORAGES=MANIFEST_STORAGES, DEBUG=False):
        call_command("collectstatic", interactive=False, verbosity=0)
        assert (tmp_path / "staticfiles.json").exists()
        for url in (reverse("public_site:home"), reverse("accounts:login")):
            resp = client.get(url)
            assert resp.status_code == 200
            assert "/static/img/logo-nxb-mark." in resp.content.decode()


def test_build_settings_use_manifest_storage():
    from portal.settings import build

    assert build.STORAGES["staticfiles"]["BACKEND"].endswith("CompressedManifestStaticFilesStorage")
