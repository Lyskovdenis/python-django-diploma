from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from catalog.forms import ReviewForm
from catalog.models import Cart, CartItem, Category, Product, Review
import json
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.http import require_GET, require_http_methods, require_POST


def catalog(request, id=None):
    categories = Category.active.filter(parent__isnull=True)

    if id:
        category = get_object_or_404(Category.active, id=id)
        products = Product.active.filter(category=category)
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
    products = Product.active.all()

    category_id = request.GET.get("category")
    if category_id:
        products = products.filter(category_id=category_id)

    title = request.GET.get("title")
    if title:
        products = products.filter(name__icontains=title)

    min_price = request.GET.get("minPrice")
    if min_price:
        products = products.filter(price__gte=min_price)

    max_price = request.GET.get("maxPrice")
    if max_price:
        products = products.filter(price__lte=max_price)

    cards = []
    for product in products:
        image = product.image_url
        cards.append({
            "id": product.id,
            "title": product.name,
            "price": str(product.price),
            "images": [
                {
                    "src": image,
                    "alt": product.name,
                }
            ],
        })

    return JsonResponse({
        "items": cards,
        "currentPage": 1,
        "lastPage": 1,
    })


def serialize_review(review):
    return {
        "author": review.user.get_full_name() or review.user.username,
        "date": review.created_at.strftime("%d.%m.%Y %H:%M"),
        "rate": review.rating,
        "text": review.text,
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
        "specifications": [],
        "tags": [],
        "reviews": [serialize_review(review) for review in reviews],
    })


@require_POST
@login_required
def product_reviews_api(request, id):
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