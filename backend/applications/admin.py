from django.contrib import admin

from .models import Application


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "service",
        "status",
        "external_reference",
        "updated_at",
    )
    list_filter = ("status", "service")
    search_fields = ("user__email", "user__username", "external_reference", "service__name")
