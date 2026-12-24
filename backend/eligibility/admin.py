from django.contrib import admin

from .models import EligibilityEvaluation, EligibilityRule


@admin.register(EligibilityRule)
class EligibilityRuleAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "service",
        "rule_code",
        "version",
        "is_active",
        "last_verified_date",
    )
    list_filter = ("is_active", "service")
    search_fields = ("name", "rule_code", "description")


@admin.register(EligibilityEvaluation)
class EligibilityEvaluationAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "service",
        "result_status",
        "classification",
        "evaluated_at",
    )
    list_filter = ("result_status", "service")
    search_fields = ("user__email", "user__username", "classification")
