"""Cấu hình app eforms — biểu mẫu điền sẵn (Mẫu 1–9) có phiên bản nội dung."""

from django.apps import AppConfig


class EformsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.eforms"
    verbose_name = "Biểu mẫu điền sẵn"
