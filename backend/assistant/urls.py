from django.urls import path

from .views import (
    ChatView,
    ConversationDetailView,
    ConversationListCreateView,
    TranscribeAudioView,
)

urlpatterns = [
    path("chat/", ChatView.as_view(), name="ai_chat"),
    path("transcribe/", TranscribeAudioView.as_view(), name="transcribe_audio"),
    path(
        "conversations/",
        ConversationListCreateView.as_view(),
        name="conversation_list_create",
    ),
    path(
        "conversations/<int:pk>/",
        ConversationDetailView.as_view(),
        name="conversation_detail",
    ),
]
