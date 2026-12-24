from django.contrib import admin

from .models import AuditLog, UserFeedback


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("action", "target_type", "target_id", "actor", "created_at")
    list_filter = ("action", "target_type")
    search_fields = ("summary", "actor__email")
    readonly_fields = ("actor", "action", "target_type", "target_id", "summary", "created_at")


@admin.register(UserFeedback)
class UserFeedbackAdmin(admin.ModelAdmin):
    list_display = ("category", "rating", "user", "created_at")
    list_filter = ("category", "rating")
    search_fields = ("message", "user__email")
