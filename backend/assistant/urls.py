
from django.urls import path
from .views import ChatView, TranscribeAudioView

urlpatterns = [
    path("chat/", ChatView.as_view(), name="ai_chat"),
    path("transcribe/", TranscribeAudioView.as_view(), name="transcribe_audio"),
]
