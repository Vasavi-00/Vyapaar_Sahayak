from django.contrib import admin

from .models import Conversation, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ("role", "source", "language", "content", "created_at")
    can_delete = False


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "language", "created_at", "updated_at")
    list_filter = ("language", "created_at")
    search_fields = ("title", "user__email", "user__username")
    inlines = [MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("conversation", "role", "source", "language", "created_at")
    list_filter = ("role", "source", "language")
    search_fields = ("content", "conversation__title")
