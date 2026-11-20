from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone
from django.templatetags.static import static
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal


class ActiveManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)


def validate_price(value):
    if value <= 0:
        raise ValidationError("Цена должна быть больше нуля.")


class Category(models.Model):
    name = models.CharField("Название", max_length=100)
    slug = models.SlugField("Slug", max_length=100, unique=True)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
        verbose_name="Родительская категория",
    )
    is_deleted = models.BooleanField("Удалена", default=False)
    deleted_at = models.DateTimeField("Дата удаления", null=True, blank=True)

    objects = models.Manager()
    active = ActiveManager()

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self):
        return self.name

    def clean(self):
        if self.parent:
            depth = 1
            parent = self.parent
            while parent.parent:
                depth += 1
                parent = parent.parent
            if depth >= 2:
                raise ValidationError(
                    "Категория может иметь не более двух уровней вложенности."
                )

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])
        self.products.update(is_deleted=True, deleted_at=self.deleted_at)



class ManufacturerQuerySet(models.QuerySet):
    def delete(self):
        count = self.filter(is_deleted=False).update(
            is_deleted=True,
            deleted_at=timezone.now(),
        )
        return count, {self.model._meta.label: count}
class ActiveManufacturerManager(
    models.Manager.from_queryset(ManufacturerQuerySet)
):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)
class Manufacturer(models.Model):
    name = models.CharField("\u041d\u0430\u0437\u0432\u0430\u043d\u0438\u0435", max_length=150, unique=True)
    slug = models.SlugField("Slug", max_length=150, unique=True)
    is_deleted = models.BooleanField("\u0423\u0434\u0430\u043b\u0451\u043d", default=False)
    deleted_at = models.DateTimeField(
        "\u0414\u0430\u0442\u0430 \u0443\u0434\u0430\u043b\u0435\u043d\u0438\u044f",
        null=True,
        blank=True,
    )
    objects = ManufacturerQuerySet.as_manager()
    active = ActiveManufacturerManager()
    class Meta:
        verbose_name = "\u041f\u0440\u043e\u0438\u0437\u0432\u043e\u0434\u0438\u0442\u0435\u043b\u044c"
        verbose_name_plural = "\u041f\u0440\u043e\u0438\u0437\u0432\u043e\u0434\u0438\u0442\u0435\u043b\u0438"
        ordering = ["name", "id"]
    def __str__(self):
        return self.name
    def delete(self, using=None, keep_parents=False):
        manager = type(self).objects
        if using is not None:
            manager = manager.using(using)
        result = manager.filter(pk=self.pk).delete()
        self.refresh_from_db(using=using)
        return result


class Tag(models.Model):
    name = models.CharField("Название", max_length=100, unique=True)
    slug = models.SlugField("Slug", max_length=100, unique=True)

    class Meta:
        verbose_name = "Тег"
        verbose_name_plural = "Теги"
        ordering = ["name", "id"]

    def __str__(self):
        return self.name


class Product(models.Model):
    manufacturer = models.ForeignKey(
        "catalog.Manufacturer",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="products",
        limit_choices_to={"is_deleted": False},
        verbose_name="\u041f\u0440\u043e\u0438\u0437\u0432\u043e\u0434\u0438\u0442\u0435\u043b\u044c",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="products",
        verbose_name="Категория",
    )
    name = models.CharField("Название", max_length=200)
    slug = models.SlugField("Slug", max_length=200, unique=True)
    description = models.TextField("Описание", blank=True)
    price = models.DecimalField(
        "Цена",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01), validate_price],
    )
    image = models.ImageField(
        "Изображение",
        upload_to="products/",
        blank=True,
        null=True,
    )
    is_popular = models.BooleanField("Популярный товар", default=False)
    is_limited = models.BooleanField("Ограниченная серия", default=False)
    is_deleted = models.BooleanField("Удалён", default=False)
    deleted_at = models.DateTimeField("Дата удаления", null=True, blank=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    objects = models.Manager()
    active = ActiveManager()

    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Товары"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    @property
    def image_url(self):
        """Возвращает загруженное фото, демо-фото или заглушку."""
        if self.image and self.image.storage.exists(self.image.name):
            return self.image.url

        demo_images = {
            "Смартфон Pro X": "smartphone.webp",
            "Ноутбук AirBook 14": "laptop.jpg",
            "Беспроводные наушники SoundPro": "headphones.webp",
            "Худи Basic Black": "hoodie.jpg",
            "Куртка Urban Wind": "jacket.jpg",
            "Рюкзак CityPack": "backpack.jpg",
            "Часы Minimal Steel": "watch.webp",
            "Футболка Classic White": "tshirt.jpeg",
        }

        filename = demo_images.get(self.name)

        if filename:
            return static(f"frontend/assets/img/demo/{filename}")

        return static("frontend/assets/img/no-image.png")

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])

    tags = models.ManyToManyField(
        Tag,
        blank=True,
        related_name="products",
        verbose_name="Теги",
    )


class Review(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Товар",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Пользователь",
    )
    rating = models.PositiveSmallIntegerField(
        "Оценка",
        validators=[MinValueValidator(1)],
    )
    text = models.TextField("Текст отзыва")
    is_deleted = models.BooleanField("Удалён", default=False)
    deleted_at = models.DateTimeField("Дата удаления", null=True, blank=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    objects = models.Manager()
    active = ActiveManager()

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "user"],
                condition=models.Q(is_deleted=False),
                name="unique_active_review_per_product",
            )
        ]

    def __str__(self):
        return f"{self.user} — {self.product}: {self.rating}/5"

    def clean(self):
        if not 1 <= self.rating <= 5:
            raise ValidationError("Оценка должна быть от 1 до 5.")

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


class Cart(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cart",
        verbose_name="Пользователь",
        null=True,
        blank=True,
    )
    session_key = models.CharField(
        "Ключ сессии",
        max_length=64,
        blank=True,
        null=True,
    )
    is_deleted = models.BooleanField("Удалена", default=False)
    deleted_at = models.DateTimeField("Дата удаления", null=True, blank=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    objects = models.Manager()
    active = ActiveManager()

    class Meta:
        verbose_name = "Корзина"
        verbose_name_plural = "Корзины"

    def __str__(self):
        if self.user:
            return f"Корзина пользователя {self.user}"
        return f"Гостевая корзина {self.session_key}"

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])
        self.items.update(is_deleted=True, deleted_at=self.deleted_at)


class CartItem(models.Model):
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Корзина",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="cart_items",
        verbose_name="Товар",
    )
    count = models.PositiveIntegerField(
        "Количество",
        default=1,
        validators=[MinValueValidator(1)],
    )
    is_deleted = models.BooleanField("Удалена", default=False)
    deleted_at = models.DateTimeField("Дата удаления", null=True, blank=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    objects = models.Manager()
    active = ActiveManager()

    class Meta:
        verbose_name = "Товар в корзине"
        verbose_name_plural = "Товары в корзине"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "product"],
                condition=models.Q(is_deleted=False),
                name="unique_active_product_per_cart",
            )
        ]

    def __str__(self):
        return f"{self.product} × {self.count}"

    @property
    def price(self):
        return self.product.price

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


class Order(models.Model):
    STATUS_DRAFT = "draft"
    STATUS_NEW = "new"
    STATUS_PAID = "paid"
    STATUS_CANCELED = "canceled"

    STATUS_CHOICES = [
        (STATUS_DRAFT, "Черновик"),
        (STATUS_NEW, "Новый"),
        (STATUS_PAID, "Оплачен"),
        (STATUS_CANCELED, "Отменён"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
        verbose_name="Пользователь",
    )
    full_name = models.CharField("ФИО", max_length=200, blank=True, null=True)
    phone = models.CharField("Телефон", max_length=32, blank=True, null=True)
    email = models.EmailField("E-mail", blank=True, null=True)
    delivery_type = models.CharField(
        "Тип доставки",
        max_length=20,
        choices=[
            ("ordinary", "Обычная доставка"),
            ("express", "Экспресс доставка"),
        ],
        blank=True,
        null=True,
    )
    city = models.CharField("Город", max_length=100, blank=True, null=True)
    address = models.TextField("Адрес", blank=True, null=True)
    payment_type = models.CharField(
        "Способ оплаты",
        max_length=20,
        choices=[
            ("online", "Онлайн картой"),
            ("someone", "Оплата при получении"),
        ],
        blank=True,
        null=True,
    )
    total_cost = models.DecimalField(
        "Итоговая стоимость",
        max_digits=10,
        decimal_places=2,
        default=0,
    )
    status = models.CharField(
        "Статус",
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_NEW,
    )
    is_deleted = models.BooleanField("Удалён", default=False)
    deleted_at = models.DateTimeField("Дата удаления", null=True, blank=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    objects = models.Manager()
    active = ActiveManager()

    class Meta:
        verbose_name = "Заказ"
        verbose_name_plural = "Заказы"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Заказ №{self.id} — {self.user}"

    def recalculate_total(self):
        self.total_cost = sum(
            item.price * item.count for item in self.items.filter(is_deleted=False)
        )
        self.save(update_fields=["total_cost"])

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])
        self.items.update(is_deleted=True, deleted_at=self.deleted_at)


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="Заказ",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="order_items",
        verbose_name="Товар",
    )
    price = models.DecimalField(
        "Цена на момент заказа",
        max_digits=10,
        decimal_places=2,
    )
    count = models.PositiveIntegerField("Количество")
    is_deleted = models.BooleanField("Удалена", default=False)
    deleted_at = models.DateTimeField("Дата удаления", null=True, blank=True)

    objects = models.Manager()
    active = ActiveManager()

    class Meta:
        verbose_name = "Товар в заказе"
        verbose_name_plural = "Товары в заказах"

    def __str__(self):
        return f"{self.product} × {self.count}"

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


class Banner(models.Model):
    title = models.CharField("Заголовок", max_length=200)
    description = models.TextField("Описание", blank=True)
    price = models.DecimalField(
        "Цена от",
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    image = models.ImageField(
        "Изображение",
        upload_to="banners/",
        blank=True,
        null=True,
    )
    link = models.CharField(
        "Ссылка",
        max_length=200,
        blank=True,
        default="/catalog/",
    )
    is_deleted = models.BooleanField("Удалён", default=False)
    deleted_at = models.DateTimeField("Дата удаления", null=True, blank=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)

    objects = models.Manager()
    active = ActiveManager()

    class Meta:
        verbose_name = "Баннер"
        verbose_name_plural = "Баннеры"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def image_url(self):
        if self.image and self.image.storage.exists(self.image.name):
            return self.image.url

        return static("frontend/assets/img/no-image.png")

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


class Sale(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="sales",
        verbose_name="Товар",
    )
    discount_percent = models.PositiveSmallIntegerField(
        "Скидка, %",
        validators=[MinValueValidator(1), MaxValueValidator(99)],
    )
    date_from = models.DateField("Дата начала", null=True, blank=True)
    date_to = models.DateField("Дата окончания", null=True, blank=True)
    is_deleted = models.BooleanField("Удалена", default=False)
    deleted_at = models.DateTimeField("Дата удаления", null=True, blank=True)

    objects = models.Manager()
    active = ActiveManager()

    class Meta:
        verbose_name = "Акция"
        verbose_name_plural = "Акции"
        ordering = ["-id"]

    def __str__(self):
        return f"{self.product} — {self.discount_percent}%"

    @property
    def sale_price(self):
        discount = Decimal(self.discount_percent) / Decimal(100)
        price = self.product.price * (Decimal(1) - discount)
        return price.quantize(Decimal("0.01"))

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="userprofile",
        verbose_name="Пользователь",
    )
    phone = models.CharField(
        "Телефон",
        max_length=32,
        blank=True,
    )
    avatar = models.ImageField(
        "Аватар",
        upload_to="avatars/",
        blank=True,
        null=True,
    )

    class Meta:
        verbose_name = "Профиль пользователя"
        verbose_name_plural = "Профили пользователей"

    def __str__(self):
        return f"Профиль {self.user}"

    @property
    def avatar_url(self):
        if self.avatar and self.avatar.storage.exists(self.avatar.name):
            return self.avatar.url

        return static("frontend/assets/img/no-image.png")

class AttributeSoftDeleteQuerySet(models.QuerySet):
    def delete(self):
        count = self.filter(is_deleted=False).update(
            is_deleted=True,
            deleted_at=timezone.now(),
        )
        return count, {self.model._meta.label: count}
class ActiveAttributeManager(
    models.Manager.from_queryset(AttributeSoftDeleteQuerySet)
):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)
class AttributeSoftDeleteModel(models.Model):
    is_deleted = models.BooleanField(
        "\u0423\u0434\u0430\u043b\u0451\u043d",
        default=False,
    )
    deleted_at = models.DateTimeField(
        "\u0414\u0430\u0442\u0430 \u0443\u0434\u0430\u043b\u0435\u043d\u0438\u044f",
        null=True,
        blank=True,
    )
    objects = AttributeSoftDeleteQuerySet.as_manager()
    active = ActiveAttributeManager()
    class Meta:
        abstract = True
    def delete(self, using=None, keep_parents=False):
        manager = type(self).objects
        if using is not None:
            manager = manager.using(using)
        result = manager.filter(pk=self.pk).delete()
        self.refresh_from_db(using=using)
        return result
class ProductAttribute(AttributeSoftDeleteModel):
    name = models.CharField(
        "\u041d\u0430\u0437\u0432\u0430\u043d\u0438\u0435",
        max_length=100,
        unique=True,
    )
    slug = models.SlugField("Slug", max_length=100, unique=True)
    class Meta:
        verbose_name = "\u0425\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0430"
        verbose_name_plural = "\u0425\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0438"
        ordering = ["name", "id"]
    def __str__(self):
        return self.name
class ProductAttributeValue(AttributeSoftDeleteModel):
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="attribute_values",
        verbose_name="\u0422\u043e\u0432\u0430\u0440",
    )
    attribute = models.ForeignKey(
        ProductAttribute,
        on_delete=models.PROTECT,
        related_name="values",
        limit_choices_to={"is_deleted": False},
        verbose_name="\u0425\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0430",
    )
    value = models.CharField(
        "\u0417\u043d\u0430\u0447\u0435\u043d\u0438\u0435",
        max_length=255,
    )
    class Meta:
        verbose_name = "\u0417\u043d\u0430\u0447\u0435\u043d\u0438\u0435 \u0445\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0438"
        verbose_name_plural = "\u0417\u043d\u0430\u0447\u0435\u043d\u0438\u044f \u0445\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a"
        ordering = ["attribute__name", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "attribute"],
                condition=models.Q(is_deleted=False),
                name="unique_active_attribute_per_product",
            )
        ]
    def __str__(self):
        return f"{self.product}: {self.attribute} = {self.value}"
    def clean(self):
        super().clean()
        self.value = (self.value or "").strip()
        if not self.value:
            raise ValidationError({
                "value": "\u0417\u043d\u0430\u0447\u0435\u043d\u0438\u0435 \u043d\u0435 \u043c\u043e\u0436\u0435\u0442 \u0431\u044b\u0442\u044c \u043f\u0443\u0441\u0442\u044b\u043c."
            })

