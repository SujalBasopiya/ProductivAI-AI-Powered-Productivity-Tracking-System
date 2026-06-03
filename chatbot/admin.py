from django.contrib import admin
from .models import ChatSession, ChatMessage, ProductivityDocument


@admin.register(ProductivityDocument)
class ProductivityDocumentAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "created_at")
    list_filter = ("category",)
    search_fields = ("title", "content")


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    readonly_fields = ("role", "content", "created_at")
    extra = 0


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ("title", "created_at", "updated_at")
    inlines = [ChatMessageInline]


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("session", "role", "created_at")
    list_filter = ("role",)
