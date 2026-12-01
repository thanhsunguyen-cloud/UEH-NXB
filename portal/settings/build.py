"""Cấu hình chỉ dùng khi đóng gói Docker để chạy collectstatic.

Giống dev (không cần cơ sở dữ liệu hay khóa bí mật thật) nhưng giữ kho file tĩnh có danh mục
(CompressedManifestStaticFilesStorage) như bản chạy thật, để tạo file staticfiles.json.
Thiếu file này thì mọi trang dùng {% static %} báo lỗi 500 trên Cloud Run.
"""

from .dev import *  # noqa: F403

STORAGES["staticfiles"]["BACKEND"] = "whitenoise.storage.CompressedManifestStaticFilesStorage"  # noqa: F405
