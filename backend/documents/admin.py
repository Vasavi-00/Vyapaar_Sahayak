from django.contrib import admin

from .models import ChecklistItem, DocumentChecklist


class ChecklistItemInline(admin.TabularInline):
    model = ChecklistItem
    extra = 0
    fields = ("display_order", "name", "requirement_type", "is_sensitive", "is_completed")


@admin.register(DocumentChecklist)
class DocumentChecklistAdmin(admin.ModelAdmin):
    list_display = ("user", "service", "created_at", "updated_at")
    search_fields = ("user__email", "user__username", "service__name")
    inlines = [ChecklistItemInline]


@admin.register(ChecklistItem)
class ChecklistItemAdmin(admin.ModelAdmin):
    list_display = ("name", "checklist", "requirement_type", "is_sensitive", "is_completed")
    list_filter = ("requirement_type", "is_sensitive", "is_completed")
