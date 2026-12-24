from django.contrib import admin

from .models import BusinessProfile


@admin.register(BusinessProfile)
class BusinessProfileAdmin(admin.ModelAdmin):
    list_display = (
        "business_name",
        "business_type",
        "sector_classification",
        "state",
        "district",
        "role",
        "preferred_language",
        "updated_at",
    )
    search_fields = (
        "business_name",
        "business_activity",
        "state",
        "district",
        "user__email",
    )
    list_filter = (
        "role",
        "business_type",
        "sector_classification",
        "establishment_status",
        "annual_turnover_range",
        "state",
        "preferred_language",
    )
