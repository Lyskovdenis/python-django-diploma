from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render

from catalog.models import Category, Product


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

    return render(request, "frontend/product.html", {
        "product": product_obj,
    })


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
        image = (
            product.image.url
            if product.image
            else "/static/frontend/assets/img/no-image.png"
        )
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