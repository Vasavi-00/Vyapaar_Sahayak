from django.urls import path

from .views import (
    ChecklistDetailView,
    ChecklistItemDownloadView,
    ChecklistItemUpdateView,
    ChecklistItemUploadView,
    ChecklistListView,
    ChecklistPDFView,
    GenerateChecklistView,
)

urlpatterns = [
    path("checklists/", ChecklistListView.as_view(), name="checklist_list"),
    path(
        "checklists/generate/",
        GenerateChecklistView.as_view(),
        name="checklist_generate",
    ),
    path(
        "checklists/<int:pk>/",
        ChecklistDetailView.as_view(),
        name="checklist_detail",
    ),
    path(
        "checklists/<int:pk>/pdf/",
        ChecklistPDFView.as_view(),
        name="checklist_pdf",
    ),
    path(
        "items/<int:item_id>/",
        ChecklistItemUpdateView.as_view(),
        name="checklist_item_update",
    ),
    path(
        "items/<int:item_id>/upload/",
        ChecklistItemUploadView.as_view(),
        name="checklist_item_upload",
    ),
    path(
        "items/<int:item_id>/download/",
        ChecklistItemDownloadView.as_view(),
        name="checklist_item_download",
    ),
]
