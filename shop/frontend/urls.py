from django.urls import path
from django.views.generic import TemplateView

from . import views

urlpatterns = [
    path("", TemplateView.as_view(template_name="frontend/index.html")),
    path("about/", TemplateView.as_view(template_name="frontend/about.html")),
    path("cart/", TemplateView.as_view(template_name="frontend/cart.html")),
    path("catalog/", views.catalog, name="catalog"),
    path("catalog/<int:id>/", views.catalog, name="category_detail"),
    path("catalog/api/", views.catalog_api, name="catalog_api"),
    path("history-order/", TemplateView.as_view(template_name="frontend/historyorder.html")),
    path("order-detail/<int:id>/", TemplateView.as_view(template_name="frontend/oneorder.html")),
    path("orders/<int:id>/", TemplateView.as_view(template_name="frontend/order.html")),
    path("payment/<int:id>/", TemplateView.as_view(template_name="frontend/payment.html")),
    path("payment-someone/", TemplateView.as_view(template_name="frontend/paymentsomeone.html")),
    path("product/<int:id>/", views.product, name="product_detail"),
    path("product/<int:id>/review/", views.add_review, name="add_review"),
    path("profile/", TemplateView.as_view(template_name="frontend/profile.html")),
    path("progress-payment/", TemplateView.as_view(template_name="frontend/progressPayment.html")),
    path("sale/", TemplateView.as_view(template_name="frontend/sale.html")),
    path("sign-in/", TemplateView.as_view(template_name="frontend/signIn.html")),
    path("sign-up/", TemplateView.as_view(template_name="frontend/signUp.html")),
    path("api/product/<int:id>/", views.product_api, name="product_api"),
    path("api/product/<int:id>/reviews/", views.product_reviews_api, name="product_reviews_api"),
    path("api/basket/", views.basket_api, name="basket_api"),
]
