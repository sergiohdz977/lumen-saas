from django.contrib import admin

from .models import ContactMessage


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "name", "email", "created_at")
    search_fields = ("user__username", "name", "email", "message")
    list_filter = ("created_at",)
    readonly_fields = ("created_at",)
