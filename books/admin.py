from django.contrib import admin

from .models import Book


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "status", "rating", "user")
    list_filter = ("status", "genre")
    search_fields = ("title", "author", "user__username")
