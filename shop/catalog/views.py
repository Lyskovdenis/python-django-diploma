import json

from django.http import JsonResponse
from django.db.models import Q

from catalog.models import Product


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
        image = product.image.url if product.image else "/static/frontend/assets/img/no-image.png"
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
        "catalogCards": cards,
        "currentPage": 1,
        "lastPage": 1,
    })
