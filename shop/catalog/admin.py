from django.contrib import admin
from django.utils import timezone

from .models import Category, Product, Review
from .models import Cart, CartItem
from .models import Banner
from .models import UserProfile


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
        "manufacturer",
        "price",
        "is_popular",
        "is_limited",
        "is_deleted",
    )
    list_filter = ("category", "manufacturer", "is_popular", "is_limited", "is_deleted")
    search_fields = ("name", "description", "manufacturer__name")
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


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "session_key", "is_deleted", "created_at")
    list_filter = ("is_deleted",)
    search_fields = ("user__username", "session_key")
    inlines = [CartItemInline]


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ("id", "cart", "product", "count", "is_deleted")
    list_filter = ("is_deleted",)
    search_fields = ("product__name", "cart__user__username")


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "link", "is_deleted")
    list_filter = ("is_deleted",)
    search_fields = ("title",)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "phone")
    search_fields = ("user__username", "user__email", "phone")
from .models import Manufacturer
@admin.register(Manufacturer)
class ManufacturerAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug", "is_deleted", "deleted_at")
    list_filter = ("is_deleted",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("is_deleted", "deleted_at")
    def delete_model(self, request, obj):
        obj.delete()
    def delete_queryset(self, request, queryset):
        queryset.delete()
