"""Nạp nội dung phiên bản 1 của Mẫu 1–4, 6–9."""

import datetime

from django.db import migrations


def forwards(apps, schema_editor):
    from apps.eforms.seed import seed_versions

    seed_versions(apps.get_model("eforms", "EFormVersion"), datetime.date(2026, 1, 1))


class Migration(migrations.Migration):
    dependencies = [("eforms", "0001_initial")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
