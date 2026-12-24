from django.contrib import admin

from .models import DocumentRequirement, GovernmentService, ServiceSource


class ServiceSourceInline(admin.TabularInline):
    model = ServiceSource
    extra = 1


class DocumentRequirementInline(admin.TabularInline):
    model = DocumentRequirement
    extra = 1
    fields = (
        "display_order",
        "name",
        "requirement_type",
        "condition_description",
        "is_sensitive",
    )


@admin.register(GovernmentService)
class GovernmentServiceAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "availability_status",
        "is_featured",
        "last_verified_date",
        "updated_at",
    )
    list_filter = ("availability_status", "category", "is_featured")
    search_fields = ("name", "slug", "short_description")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ServiceSourceInline, DocumentRequirementInline]


@admin.register(ServiceSource)
class ServiceSourceAdmin(admin.ModelAdmin):
    list_display = ("title", "service", "source_type", "is_verified", "last_verified_date")
    list_filter = ("source_type", "is_verified")


@admin.register(DocumentRequirement)
class DocumentRequirementAdmin(admin.ModelAdmin):
    list_display = ("name", "service", "requirement_type", "is_sensitive", "display_order")
    list_filter = ("requirement_type", "is_sensitive", "service")
    search_fields = ("name", "reason")
