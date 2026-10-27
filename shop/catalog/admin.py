from django.contrib import admin

from .models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "category",
        "price",
        "is_popular",
        "is_limited",
    )
    list_filter = ("category", "is_popular", "is_limited")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}