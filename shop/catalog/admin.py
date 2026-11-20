from django.contrib import admin
from catalog.models import ProductAttribute, ProductAttributeValue, Tag

from django.utils import timezone
from django.contrib import admin

from .models import Category, Product, Review
from .models import Cart, CartItem
from .models import Banner
from .models import UserProfile
from .models import Order, OrderItem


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


@admin.action(description="Soft delete выбранных корзин")
def soft_delete_carts(modeladmin, request, queryset):
    now = timezone.now()

    queryset.filter(is_deleted=False).update(
        is_deleted=True,
        deleted_at=now,
    )


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "session_key", "is_deleted", "created_at")
    list_filter = ("is_deleted",)
    search_fields = ("user__username", "session_key")
    inlines = [CartItemInline]
    actions = [soft_delete_carts]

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


@admin.action(description="Soft delete выбранных производителей")
def soft_delete_manufacturers(modeladmin, request, queryset):
    now = timezone.now()

    queryset.filter(is_deleted=False).update(
        is_deleted=True,
        deleted_at=now,
    )


@admin.register(Manufacturer)
class ManufacturerAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug", "is_deleted", "deleted_at")
    list_filter = ("is_deleted",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("is_deleted", "deleted_at")
    actions = [soft_delete_manufacturers]

    def delete_model(self, request, obj):
        obj.delete()

    def delete_queryset(self, request, queryset):
        queryset.delete()


@admin.register(ProductAttribute)
class ProductAttributeAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "slug",
        "is_deleted",
        "deleted_at",
    )
    search_fields = ("name", "slug")
    list_filter = ("is_deleted",)
    readonly_fields = ("deleted_at",)
    actions = ("soft_delete_selected",)
    def soft_delete_selected(self, request, queryset):
        count = queryset.filter(is_deleted=False).delete()[0]
        self.message_user(
            request,
            f"Soft-deleted {count} attribute(s).",
        )
    soft_delete_selected.short_description = "Soft-delete selected attributes"
@admin.register(ProductAttributeValue)
class ProductAttributeValueAdmin(admin.ModelAdmin):
    list_display = (
        "product",
        "attribute",
        "value",
        "is_deleted",
        "deleted_at",
    )
    list_filter = ("is_deleted", "attribute")
    search_fields = (
        "product__name",
        "product__slug",
        "attribute__name",
        "value",
    )
    autocomplete_fields = ("product", "attribute")
    readonly_fields = ("deleted_at",)
    actions = ("soft_delete_selected",)
    def soft_delete_selected(self, request, queryset):
        count = queryset.filter(is_deleted=False).delete()[0]
        self.message_user(
            request,
            f"Soft-deleted {count} attribute value(s).",
        )
    soft_delete_selected.short_description = "Soft-delete selected attribute values"


@admin.action(description="Soft delete выбранных заказов")
def soft_delete_orders(modeladmin, request, queryset):
    now = timezone.now()

    queryset.filter(is_deleted=False).update(
        is_deleted=True,
        deleted_at=now,
    )
    OrderItem.objects.filter(
        order__in=queryset,
        is_deleted=False,
    ).update(
        is_deleted=True,
        deleted_at=now,
    )


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ("product", "price", "count", "is_deleted")
    readonly_fields = ("deleted_at",)
    show_change_link = True


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "status",
        "total_cost",
        "created_at",
        "is_deleted",
    )
    list_filter = ("status", "is_deleted", "created_at")
    search_fields = (
        "id",
        "user__username",
        "user__email",
        "full_name",
        "phone",
        "email",
    )
    readonly_fields = ("created_at", "deleted_at")
    inlines = [OrderItemInline]
    actions = [soft_delete_orders]

    def delete_model(self, request, obj):
        obj.delete()

    def delete_queryset(self, request, queryset):
        for order in queryset:
            order.delete()


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "order",
        "product",
        "price",
        "count",
        "is_deleted",
    )
    list_filter = ("is_deleted", "product")
    search_fields = (
        "order__id",
        "order__user__username",
        "product__name",
    )
    readonly_fields = ("deleted_at",)

    def delete_model(self, request, obj):
        obj.delete()

    def delete_queryset(self, request, queryset):
        for item in queryset:
            item.delete()


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug")
    search_fields = ("name", "slug")