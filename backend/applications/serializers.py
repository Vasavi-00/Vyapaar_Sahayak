from rest_framework import serializers

from documents.models import DocumentChecklist
from eligibility.models import EligibilityEvaluation
from .models import Application


class ApplicationSerializer(serializers.ModelSerializer):
    service_slug = serializers.CharField(source="service.slug", read_only=True)
    service_name = serializers.CharField(source="service.name", read_only=True)
    official_portal_url = serializers.CharField(
        source="service.official_portal_url", read_only=True
    )
    step_by_step_guide = serializers.JSONField(
        source="service.step_by_step_guide", read_only=True
    )
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    progress = serializers.SerializerMethodField()
    checklist_summary = serializers.SerializerMethodField()
    eligibility_status = serializers.SerializerMethodField()

    class Meta:
        model = Application
        fields = [
            "id",
            "service_slug",
            "service_name",
            "official_portal_url",
            "step_by_step_guide",
            "status",
            "status_label",
            "completed_steps",
            "draft_data",
            "notes",
            "external_reference",
            "submitted_externally_at",
            "progress",
            "checklist_summary",
            "eligibility_status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "service_slug",
            "service_name",
            "official_portal_url",
            "step_by_step_guide",
            "status_label",
            "submitted_externally_at",
            "progress",
            "checklist_summary",
            "eligibility_status",
            "created_at",
            "updated_at",
        ]

    def get_progress(self, obj):
        total_steps = len(obj.service.step_by_step_guide or [])
        completed_list = obj.completed_steps if isinstance(obj.completed_steps, list) else []
        valid_steps = {
            s.get("step") for s in (obj.service.step_by_step_guide or []) if isinstance(s, dict)
        }
        completed_count = len([s for s in completed_list if s in valid_steps]) if valid_steps else len(completed_list)
        pct = round((completed_count / total_steps) * 100) if total_steps else 0
        return {
            "completed_steps_count": completed_count,
            "total_steps_count": total_steps,
            "percentage": pct,
        }

    def get_checklist_summary(self, obj):
        checklist = (
            DocumentChecklist.objects.prefetch_related("items")
            .filter(user=obj.user, service=obj.service)
            .first()
        )
        if not checklist:
            return None
        return {
            "checklist_id": checklist.id,
            **checklist.get_completion_summary(),
        }

    def get_eligibility_status(self, obj):
        ev = EligibilityEvaluation.objects.filter(
            user=obj.user, service=obj.service
        ).first()
        if not ev:
            return None
        return {
            "result_status": ev.result_status,
            "label": ev.get_result_status_display(),
            "classification": ev.classification,
        }

    def validate_completed_steps(self, value):
        if not isinstance(value, list) or not all(isinstance(x, int) for x in value):
            raise serializers.ValidationError("completed_steps must be a list of integers.")
        return sorted(set(value))
