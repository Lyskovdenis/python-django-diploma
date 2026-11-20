import json

import re
from django.db.models import Count, Max, Min, Q
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.templatetags.static import static
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import (
    require_GET,
    require_http_methods,
    require_POST,
)

from catalog.forms import ReviewForm
from catalog.models import (
    Banner,
    Cart,
    CartItem,
    Category,
    Order,
    OrderItem,
    Product,
    ProductAttribute,
    Review,
    Sale,
    Tag,
    UserProfile,
)
from frontend.tasks import send_order_confirmation_email


def get_category_tree_ids(category_id):
    """ID категории и её неудалённых потомков."""
    category_ids = set(
        Category.active.filter(pk=category_id)
        .values_list("pk", flat=True)
    )
    current_ids = category_ids.copy()

    while current_ids:
        child_ids = set(
            Category.active.filter(parent_id__in=current_ids)
            .values_list("pk", flat=True)
        )
        current_ids = child_ids - category_ids
        category_ids.update(current_ids)

    return category_ids


def catalog(request, id=None):
    categories = Category.active.filter(parent__isnull=True)

    if id:
        category = get_object_or_404(Category.active, id=id)
        products = Product.active.filter(
            category_id__in=get_category_tree_ids(category.pk)
        )
    else:
        category = None
        products = Product.active.all()

    return render(request, "frontend/catalog.html", {
        "categories": categories,
        "category": category,
        "products": products,
        "category_id": category.id if category else None,
    })


def product(request, id):
    product_obj = get_object_or_404(Product.active, id=id)
    reviews = product_obj.reviews.filter(is_deleted=False).select_related("user")
    review_form = ReviewForm()

    average_rating = None
    if reviews:
        average_rating = round(
            sum(review.rating for review in reviews) / len(reviews),
            1,
        )

    return render(request, "frontend/product.html", {
        "product": product_obj,
        "reviews": reviews,
        "review_form": review_form,
        "average_rating": average_rating,
    })


@login_required
def add_review(request, id):
    product_obj = get_object_or_404(Product.active, id=id)

    if request.method != "POST":
        return redirect("product_detail", id=product_obj.id)

    form = ReviewForm(request.POST)

    if form.is_valid():
        Review.objects.update_or_create(
            product=product_obj,
            user=request.user,
            defaults={
                "rating": form.cleaned_data["rating"],
                "text": form.cleaned_data["text"],
                "is_deleted": False,
                "deleted_at": None,
            },
        )
        messages.success(request, "Отзыв успешно добавлен.")
    else:
        messages.error(request, "Проверьте правильность заполнения формы отзыва.")

    return redirect("product_detail", id=product_obj.id)


def catalog_api(request):
    from decimal import Decimal, InvalidOperation

    from django.core.paginator import Paginator
    from django.db.models import Count, Max, Min, Q

    if request.method != "GET":
        response = JsonResponse(
            {"error": "Разрешён только GET-запрос."},
            status=405,
        )
        response["Allow"] = "GET"
        return response

    def get_param(*names, default=None):
        for name in names:
            value = request.GET.get(name)
            if value is not None and value.strip() != "":
                return value.strip()
        return default

    def parse_price(value, label):
        if value is None:
            return None

        try:
            price = Decimal(value)
        except InvalidOperation:
            raise ValueError(f"{label}: укажите корректное число.")

        if not price.is_finite() or price < 0 or price > Decimal("99999999.99"):
            raise ValueError(
                f"{label}: допустима цена от 0 до 99999999.99."
            )

        if price != price.quantize(Decimal("0.01")):
            raise ValueError(f"{label}: допустимо не более двух знаков после запятой.")

        return price

    try:
        category_value = get_param("category")
        category_id = int(category_value) if category_value is not None else None

        if category_id is not None and category_id < 1:
            raise ValueError("Некорректная категория.")

        min_price = parse_price(
            get_param("filter[minPrice]", "minPrice"),
            "Минимальная цена",
        )
        max_price = parse_price(
            get_param("filter[maxPrice]", "maxPrice"),
            "Максимальная цена",
        )

        if (
            min_price is not None
            and max_price is not None
            and min_price > max_price
        ):
            raise ValueError("Минимальная цена не может быть больше максимальной.")

        current_page = int(get_param("currentPage", default="1"))
        limit = int(get_param("limit", default="20"))

        if current_page < 1:
            raise ValueError("Номер страницы должен быть больше нуля.")

        if not 1 <= limit <= 100:
            raise ValueError("Количество товаров на странице должно быть от 1 до 100.")

    except (ValueError, InvalidOperation) as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    sort = get_param("sort", default="date")
    sort_type = get_param("sortType", default="dec")

    sort_fields = {
        "rating": "is_popular",
        "price": "price",
        "reviews": "review_count",
        "date": "created_at",
    }

    if sort not in sort_fields:
        return JsonResponse({"error": "Неизвестный способ сортировки."}, status=400)

    if sort_type not in {"inc", "dec"}:
        return JsonResponse({"error": "Неизвестное направление сортировки."}, status=400)

    products = Product.active.filter(category__is_deleted=False)

    if category_id is not None:
        products = products.filter(
            category_id__in=get_category_tree_ids(category_id)
        )

    price_bounds = products.aggregate(
        min_price=Min("price"),
        max_price=Max("price"),
    )
    price_range = {
        "min": str(price_bounds["min_price"] or Decimal("0.00")),
        "max": str(price_bounds["max_price"] or Decimal("0.00")),
    }

    from catalog.models import Manufacturer
    manufacturers = list(
        Manufacturer.active.filter(products__in=products)
        .order_by("name", "id")
        .values("id", "name")
        .distinct()
    )
    attribute_options = []
    attribute_queryset = (
        ProductAttribute.active.filter(
            values__is_deleted=False,
            values__product__in=products,
        )
        .distinct()
        .order_by("name", "id")
    )

    for attribute in attribute_queryset:
        values = list(
            attribute.values.filter(
                is_deleted=False,
                product__in=products,
            )
            .values_list("value", flat=True)
            .distinct()
            .order_by("value")
        )
        for value in values:
            attribute_options.append(
                {
                    "id": f"{attribute.id}:{value}",
                    "name": attribute.name,
                    "slug": attribute.slug,
                    "value": f"{attribute.slug}:{value}",
                    "label": f"{attribute.name}: {value}",
                }
            )

    manufacturer_value = get_param("filter[manufacturer]", "manufacturer")
    if manufacturer_value is not None:
        try:
            manufacturer_id = int(manufacturer_value)
        except (TypeError, ValueError):
            return JsonResponse(
                {"error": "\u041d\u0435\u043a\u043e\u0440\u0440\u0435\u043a\u0442\u043d\u044b\u0439 \u043f\u0440\u043e\u0438\u0437\u0432\u043e\u0434\u0438\u0442\u0435\u043b\u044c."},
                status=400,
            )
        if manufacturer_id < 1 or not Manufacturer.active.filter(
            pk=manufacturer_id
        ).exists():
            return JsonResponse(
                {"error": "\u041f\u0440\u043e\u0438\u0437\u0432\u043e\u0434\u0438\u0442\u0435\u043b\u044c \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d \u0438\u043b\u0438 \u0443\u0434\u0430\u043b\u0451\u043d."},
                status=400,
            )
        products = products.filter(manufacturer_id=manufacturer_id)
    attribute_filters = [
        value
        for value in request.GET.getlist("filter[attribute]")
        if value.strip()
    ]
    for attribute_filter in attribute_filters:
        if ":" not in attribute_filter:
            return JsonResponse(
                {
                    "error": (
                        "\u0425\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0430 "
                        "\u0434\u043e\u043b\u0436\u043d\u0430 \u0431\u044b\u0442\u044c "
                        "\u0432 \u0444\u043e\u0440\u043c\u0430\u0442\u0435 "
                        "slug:\u0437\u043d\u0430\u0447\u0435\u043d\u0438\u0435."
                    )
                },
                status=400,
            )
        attribute_slug, attribute_value = attribute_filter.split(":", 1)
        attribute_slug = attribute_slug.strip()
        attribute_value = attribute_value.strip()
        if not attribute_slug or not attribute_value:
            return JsonResponse(
                {
                    "error": (
                        "\u0425\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0430 "
                        "\u0434\u043e\u043b\u0436\u043d\u0430 \u0431\u044b\u0442\u044c "
                        "\u0432 \u0444\u043e\u0440\u043c\u0430\u0442\u0435 "
                        "slug:\u0437\u043d\u0430\u0447\u0435\u043d\u0438\u0435."
                    )
                },
                status=400,
            )
        attribute_exists = ProductAttribute.active.filter(
            slug=attribute_slug,
        ).exists()
        if not attribute_exists:
            return JsonResponse(
                {
                    "error": (
                        "\u0425\u0430\u0440\u0430\u043a\u0442\u0435\u0440\u0438\u0441\u0442\u0438\u043a\u0430 "
                        "\u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d\u0430."
                    )
                },
                status=400,
            )
        products = products.filter(
            attribute_values__attribute__slug=attribute_slug,
            attribute_values__value=attribute_value,
            attribute_values__is_deleted=False,
            attribute_values__attribute__is_deleted=False,
        )
    name = get_param("filter[name]", "title", default="").strip()
    if name:
        products = products.filter(name__iregex=re.escape(name))

    if min_price is not None:
        products = products.filter(price__gte=min_price)

    if max_price is not None:
        products = products.filter(price__lte=max_price)

    if sort == "reviews":
        products = products.annotate(
            review_count=Count(
                "reviews",
                filter=Q(reviews__is_deleted=False),
            )
        )

    ordering = sort_fields[sort]
    if sort_type == "dec":
        ordering = "-" + ordering

    products = products.order_by(ordering, "id")

    paginator = Paginator(products, limit)
    page = paginator.get_page(current_page)

    cards = [
        {
            "id": product.id,
            "title": product.name,
            "price": str(product.price),
            "images": [
                {
                    "src": product.image_url,
                    "alt": product.name,
                }
            ],
        }
        for product in page.object_list
    ]

    return JsonResponse({
        "items": cards,
        "currentPage": page.number,
        "lastPage": paginator.num_pages,
        "total": paginator.count,
        "priceRange": price_range,
        "manufacturers": manufacturers,
        "attributes": attribute_options,
    })




def serialize_review(review):
    user = review.user
    full_name = user.get_full_name() if user else ""
    author = full_name or (user.username if user else "")
    created_at = review.created_at.strftime("%d.%m.%Y %H:%M")
    return {
        "id": review.id,
        "author": author,
        "rating": review.rating,
        "rate": review.rating,
        "text": review.text,
        "createdAt": created_at,
        "date": created_at,
    }
@require_GET
def product_api(request, id):
    product_obj = get_object_or_404(Product.active, id=id)
    reviews = product_obj.reviews.filter(is_deleted=False).select_related("user")

    return JsonResponse({
        "id": product_obj.id,
        "title": product_obj.name,
        "price": str(product_obj.price),
        "description": product_obj.description,
        "fullDescription": product_obj.description,
        "images": [
            {
                "src": product_obj.image_url,
                "alt": product_obj.name,
            }
        ],
        "specifications": [
            {
                "name": value.attribute.name,
                "value": value.value,
            }
            for value in product_obj.attribute_values.filter(
                is_deleted=False,
                attribute__is_deleted=False,
            ).select_related("attribute")
        ],
        "tags": [
    {
        "id": tag.id,
        "name": tag.name,
        "slug": tag.slug,
    }
    for tag in product_obj.tags.all()
],
        "reviews": [serialize_review(review) for review in reviews],
    })


@require_POST
def product_reviews_api(request, id):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"detail": "Authentication required."},
            status=401,
        )
    product_obj = get_object_or_404(Product.active, id=id)

    content_type = request.content_type or ""

    if "application/json" in content_type:
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse(
                {"error": "Некорректный формат JSON."},
                status=400,
            )
    else:
        payload = request.POST.dict()

    try:
        rating = int(payload.get("rate"))
    except (TypeError, ValueError):
        return JsonResponse(
            {"error": "Оценка должна быть числом от 1 до 5."},
            status=400,
        )

    text = str(payload.get("text", "")).strip()

    if not 1 <= rating <= 5:
        return JsonResponse(
            {"error": "Оценка должна быть от 1 до 5."},
            status=400,
        )

    if len(text) < 10:
        return JsonResponse(
            {"error": "Отзыв должен содержать минимум 10 символов."},
            status=400,
        )

    Review.objects.update_or_create(
        product=product_obj,
        user=request.user,
        defaults={
            "rating": rating,
            "text": text,
            "is_deleted": False,
            "deleted_at": None,
        },
    )

    reviews = product_obj.reviews.filter(is_deleted=False).select_related("user")

    return JsonResponse(
        [serialize_review(review) for review in reviews],
        status=201,
        safe=False,
    )


def get_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    if not request.session.session_key:
        request.session.create()

    cart, _ = Cart.objects.get_or_create(
        session_key=request.session.session_key,
        user=None,
    )
    return cart


def serialize_cart_item(item):
    return {
        "id": item.product.id,
        "title": item.product.name,
        "price": str(item.price),
        "count": item.count,
        "images": [
            {
                "src": item.product.image_url,
                "alt": item.product.name,
            }
        ],
    }


def serialize_basket(cart):
    items = cart.items.filter(is_deleted=False).select_related("product")
    return [serialize_cart_item(item) for item in items]


@require_http_methods(["GET", "POST", "DELETE"])
def basket_api(request):
    cart = get_cart(request)

    if request.method == "GET":
        return JsonResponse(serialize_basket(cart), safe=False)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Некорректный формат запроса."},
            status=400,
        )

    try:
        product_id = int(payload.get("id"))
        count = int(payload.get("count", 1))
    except (TypeError, ValueError):
        return JsonResponse(
            {"error": "Некорректный идентификатор товара или количество."},
            status=400,
        )

    product = Product.active.filter(id=product_id).first()

    if not product:
        return JsonResponse(
            {"error": "Товар не найден."},
            status=404,
        )

    if count < 1:
        return JsonResponse(
            {"error": "Количество должно быть не меньше 1."},
            status=400,
        )

    if request.method == "POST":
        item = cart.items.filter(
            product=product,
            is_deleted=False,
        ).first()

        if item:
            item.count += count
            item.is_deleted = False
            item.deleted_at = None
            item.save(update_fields=["count", "is_deleted", "deleted_at"])
        else:
            CartItem.objects.create(
                cart=cart,
                product=product,
                count=count,
            )

        return JsonResponse(
            serialize_basket(cart),
            status=201,
            safe=False,
        )

    item = cart.items.filter(
        product_id=product_id,
        is_deleted=False,
    ).first()

    if not item:
        return JsonResponse(
            {"error": "Товар отсутствует в корзине."},
            status=404,
        )

    if count >= item.count:
        item.delete()
    else:
        item.count -= count
        item.save(update_fields=["count"])

    return JsonResponse(serialize_basket(cart), safe=False)


def serialize_order_product(item):
    return {
        "id": item.product.id,
        "title": item.product.name,
        "description": item.product.description,
        "price": float(item.price),
        "count": item.count,
        "images": [
            {
                "src": item.product.image_url,
                "alt": item.product.name,
            }
        ],
    }


def serialize_order(order):
    return {
        "id": order.id,
        "createdAt": order.created_at.strftime("%d.%m.%Y %H:%M"),
        "fullName": order.full_name,
        "phone": order.phone,
        "email": order.email,
        "deliveryType": order.delivery_type,
        "city": order.city,
        "address": order.address,
        "paymentType": order.payment_type,
        "status": order.status,
        "totalCost": float(order.total_cost),
        "products": [
            serialize_order_product(item)
            for item in order.items.filter(is_deleted=False).select_related("product")
        ],
    }


@login_required
@require_POST
def create_order_api(request):
    cart = get_cart(request)
    cart_items = cart.items.filter(is_deleted=False).select_related("product")

    if not cart_items:
        return JsonResponse(
            {"error": "Корзина пуста."},
            status=400,
        )

    order = Order.objects.create(
        user=request.user,
        status=Order.STATUS_DRAFT,
    )

    for cart_item in cart_items:
        OrderItem.objects.create(
            order=order,
            product=cart_item.product,
            price=cart_item.product.price,
            count=cart_item.count,
        )

    order.recalculate_total()
    cart.items.update(is_deleted=True, deleted_at=timezone.now())

    return JsonResponse(
        {"orderId": order.id},
        status=201,
    )


@login_required
@require_http_methods(["GET", "POST"])
def order_api(request, id):
    order = get_object_or_404(
        Order.active,
        id=id,
        user=request.user,
    )

    if order.status == Order.STATUS_PAID:
        return JsonResponse(
            {"error": "Заказ уже оплачен и не может быть изменён."},
            status=400,
        )

    if request.method == "GET":
        return JsonResponse(serialize_order(order))

    return confirm_order_data(request, order)


def confirm_order_data(request, order):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Некорректный формат запроса."},
            status=400,
        )

    full_name = str(payload.get("fullName", "")).strip()
    phone = str(payload.get("phone", "")).strip()
    email = str(payload.get("email", "")).strip()
    delivery_type = payload.get("deliveryType")
    city = str(payload.get("city", "")).strip()
    address = str(payload.get("address", "")).strip()
    payment_type = payload.get("paymentType")

    errors = {}

    if len(full_name) < 3:
        errors["fullName"] = "Укажите ФИО."

    if not phone:
        errors["phone"] = "Укажите телефон."

    if "@" not in email or "." not in email:
        errors["email"] = "Укажите корректный e-mail."

    if delivery_type not in ["ordinary", "express"]:
        errors["deliveryType"] = "Выберите способ доставки."

    if not city:
        errors["city"] = "Укажите город."

    if not address:
        errors["address"] = "Укажите адрес доставки."

    if payment_type not in ["online", "someone"]:
        errors["paymentType"] = "Выберите способ оплаты."

    if errors:
        return JsonResponse(
            {"errors": errors},
            status=400,
        )

    order.full_name = full_name
    order.phone = phone
    order.email = email
    order.delivery_type = delivery_type
    order.city = city
    order.address = address
    order.payment_type = payment_type
    order.status = Order.STATUS_NEW
    order.save()
    send_order_confirmation_email.delay(order.id)

    return JsonResponse(
        {"orderId": order.id},
        status=200,
    )


@login_required
@require_POST
def sign_out_api(request):
    logout(request)

    return JsonResponse({"detail": "Вы вышли из аккаунта."})


@require_POST
def sign_up_api(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Некорректный формат запроса."},
            status=400,
        )

    name = str(payload.get("name", "")).strip()
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", "")).strip()

    errors = {}

    if len(name) < 2:
        errors["name"] = "Укажите имя."

    if len(username) < 3:
        errors["username"] = "Логин должен содержать минимум 3 символа."

    if len(password) < 6:
        errors["password"] = "Пароль должен содержать минимум 6 символов."

    if errors:
        return JsonResponse(
            {"errors": errors},
            status=400,
        )

    if User.objects.filter(username=username).exists():
        return JsonResponse(
            {"errors": {"username": "Такой логин уже занят."}},
            status=400,
        )

    user = User.objects.create_user(
        username=username,
        password=password,
        first_name=name,
    )

    login(request, user)

    return JsonResponse(
        {"detail": "Регистрация выполнена."},
        status=201,
    )


@login_required
@require_POST
def payment_api(request, id):
    order = get_object_or_404(
        Order.active,
        id=id,
        user=request.user,
    )

    if order.status == Order.STATUS_DRAFT:
        return JsonResponse(
            {"error": "Сначала подтвердите данные заказа."},
            status=400,
        )

    if order.status == Order.STATUS_PAID:
        return JsonResponse(
            {"error": "Заказ уже оплачен."},
            status=400,
        )

    order.status = Order.STATUS_PAID
    order.save(update_fields=["status"])

    return JsonResponse(
        {"detail": "Оплата выполнена."},
        status=200,
    )


def serialize_order_short(order):
    return {
        "id": order.id,
        "createdAt": order.created_at.strftime("%d.%m.%Y %H:%M"),
        "status": order.status,
        "deliveryType": order.delivery_type,
        "paymentType": order.payment_type,
        "totalCost": float(order.total_cost),
        "products": [
            {
                "id": item.product.id,
                "title": item.product.name,
                "price": float(item.price),
                "count": item.count,
                "images": [
                    {
                        "src": item.product.image_url,
                        "alt": item.product.name,
                    }
                ],
            }
            for item in order.items.filter(is_deleted=False).select_related("product")
        ],
    }


@login_required
@require_GET
def orders_api(request):
    orders = (
        Order.active
        .filter(user=request.user)
        .exclude(status=Order.STATUS_DRAFT)
        .prefetch_related("items__product")
        .order_by("-created_at")
    )

    return JsonResponse(
        [serialize_order_short(order) for order in orders],
        safe=False,
    )


@login_required
def order_page(request, order_id):
    order = get_object_or_404(
        Order.active,
        id=order_id,
        user=request.user,
    )

    context = {
        "order": order,
    }

    return render(request, "frontend/order.html", context)


CATEGORY_IMAGE_PATHS = {
    "электроника": "frontend/assets/img/demo/laptop.jpg",
    "аксессуары": "frontend/assets/img/demo/watch.webp",
    "одежда": "frontend/assets/img/demo/hoodie.jpg",
    "смартфоны": "frontend/assets/img/demo/smartphone.webp",
    "ноутбуки": "frontend/assets/img/demo/laptop.jpg",
    "аудио": "frontend/assets/img/demo/headphones.webp",
    "сумки и рюкзаки": "frontend/assets/img/demo/backpack.jpg",
    "часы": "frontend/assets/img/demo/watch.webp",
}

DEFAULT_CATEGORY_IMAGE = "frontend/assets/img/no-image.png"


def get_category_image(category):
    image_path = CATEGORY_IMAGE_PATHS.get(
        category.name.strip().casefold(),
        DEFAULT_CATEGORY_IMAGE,
    )
    return {
        "src": static(image_path),
        "alt": category.name,
    }


@require_GET
def categories_api(request):
    categories = Category.active.filter(parent__isnull=True)

    data = []

    for category in categories:
        subcategories = category.children.filter(is_deleted=False)

        subcategories_data = []
        for subcategory in subcategories:
            subcategories_data.append({
                "id": subcategory.id,
                "title": subcategory.name,
                "image": get_category_image(subcategory),
            })

        data.append({
            "id": category.id,
            "title": category.name,
            "image": get_category_image(category),
            "subcategories": subcategories_data,
        })

    return JsonResponse(data, safe=False)


def serialize_banner(banner):
    return {
        "id": banner.id,
        "title": banner.title,
        "description": banner.description,
        "price": str(banner.price) if banner.price is not None else "",
        "images": [
            {
                "src": banner.image_url,
                "alt": banner.title,
            }
        ],
        "link": banner.link,
    }


@require_GET
def banners_api(request):
    banners = Banner.active.all()

    return JsonResponse(
        [serialize_banner(banner) for banner in banners],
        safe=False,
    )


def serialize_product_card(product):
    return {
        "id": product.id,
        "title": product.name,
        "price": str(product.price),
        "description": product.description,
        "images": [
            {
                "src": product.image_url,
                "alt": product.name,
            }
        ],
    }


@require_GET
def popular_products_api(request):
    products = Product.active.filter(is_popular=True)[:8]

    return JsonResponse(
        [serialize_product_card(product) for product in products],
        safe=False,
    )


@require_GET
def limited_products_api(request):
    products = Product.active.filter(is_limited=True)[:8]

    return JsonResponse(
        [serialize_product_card(product) for product in products],
        safe=False,
    )


def serialize_profile(user):
    profile = getattr(user, "userprofile", None)

    return {
        "pk": user.pk,
        "username": user.username,
        "fullName": user.get_full_name(),
        "email": user.email,
        "phone": profile.phone if profile else "",
        "avatar": {
            "src": profile.avatar_url if profile else "",
            "alt": user.username,
        },
    }


@login_required
@require_http_methods(["GET", "POST"])
def profile_api(request):
    if request.method == "GET":
        return JsonResponse(serialize_profile(request.user))

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Некорректный формат запроса."},
            status=400,
        )

    user = request.user

    full_name = str(payload.get("fullName", "")).strip()
    phone = str(payload.get("phone", "")).strip()
    email = str(payload.get("email", "")).strip()

    errors = {}

    if len(full_name) < 2:
        errors["fullName"] = "Укажите ФИО."

    if not phone:
        errors["phone"] = "Укажите телефон."

    if "@" not in email or "." not in email:
        errors["email"] = "Укажите корректный e-mail."

    if errors:
        return JsonResponse({"errors": errors}, status=400)

    name_parts = full_name.split(" ", 1)
    user.first_name = name_parts[0]
    user.last_name = name_parts[1] if len(name_parts) > 1 else ""
    user.email = email
    user.save()

    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.phone = phone
    profile.save()

    return JsonResponse(serialize_profile(user))


@login_required
@require_POST
def profile_avatar_api(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    avatar = request.FILES.get("avatar")

    if not avatar:
        return JsonResponse(
            {"error": "Выберите файл аватара."},
            status=400,
        )

    profile.avatar = avatar
    profile.save()

    return JsonResponse(serialize_profile(request.user))


@login_required
@require_POST
def profile_password_api(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Некорректный формат запроса."},
            status=400,
        )

    current_password = str(payload.get("currentPassword", ""))
    new_password = str(payload.get("newPassword", ""))

    errors = {}

    if not request.user.check_password(current_password):
        errors["currentPassword"] = "Текущий пароль указан неверно."

    if len(new_password) < 6:
        errors["newPassword"] = "Пароль должен содержать минимум 6 символов."

    if errors:
        return JsonResponse({"errors": errors}, status=400)

    request.user.set_password(new_password)
    request.user.save()

    return JsonResponse({"detail": "Пароль успешно изменён."})


@require_POST
def sign_in_api(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse(
            {"error": "Некорректный формат запроса."},
            status=400,
        )

    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", ""))

    errors = {}

    if not username:
        errors["username"] = "Укажите логин."

    if not password:
        errors["password"] = "Укажите пароль."

    if errors:
        return JsonResponse({"errors": errors}, status=400)

    user = authenticate(
        request,
        username=username,
        password=password,
    )

    if user is None:
        return JsonResponse(
            {"errors": {"password": "Неверный логин или пароль."}},
            status=400,
        )

    login(request, user)

    return JsonResponse(
        {"detail": "Вы вошли в аккаунт."},
        status=200,
    )


@require_GET
def tags_api(request):
    tags = Tag.objects.all().order_by("name", "id")

    return JsonResponse(
        [
            {
                "id": tag.id,
                "name": tag.name,
                "slug": tag.slug,
            }
            for tag in tags
        ],
        safe=False,
    )


@require_GET
def sales_api(request):
    from django.core.paginator import Paginator
    from decimal import Decimal

    try:
        current_page = int(request.GET.get("currentPage", "1"))
    except (TypeError, ValueError):
        return JsonResponse(
            {"error": "Номер страницы должен быть числом."},
            status=400,
        )

    if current_page < 1:
        return JsonResponse(
            {"error": "Номер страницы должен быть больше нуля."},
            status=400,
        )

    today = timezone.localdate()

    sales = (
        Sale.active
        .filter(
            Q(date_from__isnull=True) | Q(date_from__lte=today),
            Q(date_to__isnull=True) | Q(date_to__gte=today),
            product__is_deleted=False,
        )
        .select_related("product")
        .order_by("-id")
    )

    paginator = Paginator(sales, 8)
    page = paginator.get_page(current_page)

    items = []

    for sale in page.object_list:
        product = sale.product

        items.append({
            "id": product.id,
            "title": product.name,
            "price": str(product.price),
            "salePrice": str(sale.sale_price),
            "dateFrom": sale.date_from.isoformat() if sale.date_from else "",
            "dateTo": sale.date_to.isoformat() if sale.date_to else "",
            "images": [
                {
                    "src": product.image_url,
                    "alt": product.name,
                }
            ],
        })

    return JsonResponse({
        "items": items,
        "currentPage": page.number,
        "lastPage": paginator.num_pages,
        "total": paginator.count,
    })