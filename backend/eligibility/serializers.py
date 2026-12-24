from rest_framework import serializers

from .models import EligibilityEvaluation, EligibilityRule


class EligibilityRuleSerializer(serializers.ModelSerializer):
    service_slug = serializers.CharField(source="service.slug", read_only=True)
    service_name = serializers.CharField(source="service.name", read_only=True)

    class Meta:
        model = EligibilityRule
        fields = [
            "id",
            "service_slug",
            "service_name",
            "rule_code",
            "name",
            "version",
            "description",
            "parameters",
            "source_label",
            "source_url",
            "last_verified_date",
            "is_active",
        ]


class EligibilityEvaluationSerializer(serializers.ModelSerializer):
    service_slug = serializers.CharField(source="service.slug", read_only=True)
    service_name = serializers.CharField(source="service.name", read_only=True)
    official_portal_url = serializers.CharField(
        source="service.official_portal_url", read_only=True
    )
    result_status_label = serializers.CharField(
        source="get_result_status_display", read_only=True
    )
    rule_applied = serializers.SerializerMethodField()
    source_label = serializers.SerializerMethodField()
    source_url = serializers.SerializerMethodField()
    last_verified_date = serializers.SerializerMethodField()

    class Meta:
        model = EligibilityEvaluation
        fields = [
            "id",
            "service_slug",
            "service_name",
            "official_portal_url",
            "result_status",
            "result_status_label",
            "classification",
            "reason",
            "relevant_business_info",
            "missing_fields",
            "rule_applied",
            "source_label",
            "source_url",
            "last_verified_date",
            "evaluated_at",
        ]

    def get_rule_applied(self, obj):
        if not obj.rule:
            return None
        return {
            "rule_code": obj.rule.rule_code,
            "name": obj.rule.name,
            "version": obj.rule.version,
        }

    def get_source_label(self, obj):
        return obj.rule.source_label if obj.rule else obj.service.name

    def get_source_url(self, obj):
        return obj.rule.source_url if obj.rule else obj.service.official_portal_url

    def get_last_verified_date(self, obj):
        if obj.rule and obj.rule.last_verified_date:
            return obj.rule.last_verified_date.isoformat()
        if obj.service.last_verified_date:
            return obj.service.last_verified_date.isoformat()
        return None
