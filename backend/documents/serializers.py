from rest_framework import serializers

from .models import ChecklistItem, DocumentChecklist


class ChecklistItemSerializer(serializers.ModelSerializer):
    has_file = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = ChecklistItem
        fields = [
            "id",
            "name",
            "name_hi",
            "name_te",
            "reason",
            "requirement_type",
            "condition_description",
            "accepted_formats",
            "instructions",
            "is_sensitive",
            "is_completed",
            "notes",
            "original_filename",
            "has_file",
            "download_url",
            "uploaded_at",
            "display_order",
        ]
        read_only_fields = [
            "id",
            "name",
            "name_hi",
            "name_te",
            "reason",
            "requirement_type",
            "condition_description",
            "accepted_formats",
            "instructions",
            "is_sensitive",
            "original_filename",
            "has_file",
            "download_url",
            "uploaded_at",
            "display_order",
        ]

    def get_has_file(self, obj):
        return bool(obj.uploaded_file)

    def get_download_url(self, obj):
        if not obj.uploaded_file:
            return None
        return f"/api/documents/items/{obj.id}/download/"


class DocumentChecklistSerializer(serializers.ModelSerializer):
    service_slug = serializers.CharField(source="service.slug", read_only=True)
    service_name = serializers.CharField(source="service.name", read_only=True)
    official_portal_url = serializers.CharField(
        source="service.official_portal_url", read_only=True
    )
    summary = serializers.SerializerMethodField()
    items = ChecklistItemSerializer(many=True, read_only=True)

    class Meta:
        model = DocumentChecklist
        fields = [
            "id",
            "service_slug",
            "service_name",
            "official_portal_url",
            "summary",
            "items",
            "created_at",
            "updated_at",
        ]

    def get_summary(self, obj):
        return obj.get_completion_summary()
