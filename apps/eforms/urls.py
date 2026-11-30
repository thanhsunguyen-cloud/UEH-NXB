"""URL biểu mẫu điền sẵn."""

from django.urls import path

from . import views

app_name = "eforms"

urlpatterns = [
    path("quan-ly/", views.EFormLibraryView.as_view(), name="library"),
    path("quan-ly/<str:code>/sua/", views.EFormVersionCreateView.as_view(), name="version_create"),
    path(
        "quan-ly/phien-ban/<int:pk>/",
        views.EFormVersionPrintView.as_view(),
        name="version_print",
    ),
    path("ho-so/<uuid:case_id>/<str:code>/", views.EFormFillView.as_view(), name="fill"),
    path("ho-so/<uuid:case_id>/<str:code>/in/", views.EFormPrintView.as_view(), name="print"),
    path("ho-so/<uuid:case_id>/<str:code>/word/", views.EFormWordView.as_view(), name="word"),
    path(
        "ho-so/<uuid:case_id>/<str:code>/phien-ban-moi/",
        views.EFormUpgradeView.as_view(),
        name="upgrade",
    ),
]
