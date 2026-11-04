from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from catalog.forms import ReviewForm
from catalog.models import Category, Product, Review
import json
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_GET, require_POST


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