from rest_framework import serializers

from .models import Notification, NotificationPreference


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "title",
            "message",
            "category",
            "link",
            "is_read",
            "created_at",
        ]
        read_only_fields = ["id", "title", "message", "category", "link", "created_at"]


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = [
            "in_app_enabled",
            "email_reminders_enabled",
            "pending_doc_reminders",
            "application_updates",
            "service_updates",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]
