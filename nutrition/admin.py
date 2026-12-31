from django.contrib import admin

from .models import Food, Weight


@admin.register(Food)
class FoodAdmin(admin.ModelAdmin):
    list_display = ("name", "date", "calories", "user")
    list_filter = ("date",)
    search_fields = ("name", "user__username")


@admin.register(Weight)
class WeightAdmin(admin.ModelAdmin):
    list_display = ("date", "weight", "user")
    list_filter = ("date",)
    search_fields = ("user__username",)
