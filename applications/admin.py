from django.contrib import admin

from .models import Application, Contact


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("title", "company", "status", "user", "created_at")
    list_filter = ("status", "created_at", "updated_at")
    search_fields = ("title", "company", "user__username")


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "role", "user")
    list_filter = ("role",)
    search_fields = ("name", "company", "user__username")
