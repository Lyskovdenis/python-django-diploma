from django.contrib import admin
from django.utils import timezone

from .models import Category, Product, Review


@admin.action(description="Soft delete выбранных товаров")
def soft_delete_products(modeladmin, request, queryset):
    now = timezone.now()
    queryset.update(is_deleted=True, deleted_at=now)


@admin.action(description="Soft delete выбранных категорий")
def soft_delete_categories(modeladmin, request, queryset):
    now = timezone.now()
    queryset.update(is_deleted=True, deleted_at=now)


@admin.action(description="Soft delete выбранных отзывов")
def soft_delete_reviews(modeladmin, request, queryset):
    now = timezone.now()
    queryset.update(is_deleted=True, deleted_at=now)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "parent", "slug", "is_deleted")
    list_filter = ("is_deleted", "parent")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    actions = [soft_delete_categories]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "name",
        "category",
        "price",
        "is_popular",
        "is_limited",
        "is_deleted",
    )
    list_filter = ("category", "is_popular", "is_limited", "is_deleted")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    actions = [soft_delete_products]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "product",
        "user",
        "rating",
        "created_at",
        "is_deleted",
    )
    list_filter = ("rating", "is_deleted", "created_at")
    search_fields = ("product__name", "user__username", "text")
    actions = [soft_delete_reviews]
