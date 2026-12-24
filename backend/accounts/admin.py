from django.contrib import admin
from .models import BusinessProfile


@admin.register(BusinessProfile)
class BusinessProfileAdmin(admin.ModelAdmin):

    list_display = (
        "business_name",
        "business_type",
        "state",
        "district",
        "preferred_language",
    )

    search_fields = (
        "business_name",
        "state",
        "district",
        "user__email",
    )

    list_filter = (
        "business_type",
        "state",
        "preferred_language",
    )