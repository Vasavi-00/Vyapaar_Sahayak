from rest_framework import serializers

from .models import DocumentRequirement, GovernmentService, ServiceSource


class ServiceSourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceSource
        fields = [
            "id",
            "title",
            "url",
            "source_type",
            "last_verified_date",
            "is_verified",
        ]


class DocumentRequirementSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentRequirement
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
            "display_order",
        ]


class GovernmentServiceListSerializer(serializers.ModelSerializer):
    category_label = serializers.CharField(source="get_category_display", read_only=True)
    document_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = GovernmentService
        fields = [
            "id",
            "slug",
            "name",
            "name_hi",
            "name_te",
            "category",
            "category_label",
            "short_description",
            "short_description_hi",
            "short_description_te",
            "applicable_categories",
            "official_portal_url",
            "availability_status",
            "is_featured",
            "last_verified_date",
            "document_count",
        ]


class GovernmentServiceDetailSerializer(serializers.ModelSerializer):
    category_label = serializers.CharField(source="get_category_display", read_only=True)
    sources = ServiceSourceSerializer(many=True, read_only=True)
    document_requirements = DocumentRequirementSerializer(many=True, read_only=True)

    class Meta:
        model = GovernmentService
        fields = [
            "id",
            "slug",
            "name",
            "name_hi",
            "name_te",
            "category",
            "category_label",
            "short_description",
            "short_description_hi",
            "short_description_te",
            "detailed_description",
            "applicable_categories",
            "eligibility_summary",
            "required_information",
            "step_by_step_guide",
            "fees_info",
            "processing_info",
            "official_portal_url",
            "availability_status",
            "is_featured",
            "last_verified_date",
            "verification_notes",
            "sources",
            "document_requirements",
            "updated_at",
        ]
