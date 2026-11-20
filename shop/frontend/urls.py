from django.urls import path
from django.views.generic import TemplateView
from django.contrib.staticfiles.views import serve
from django.views.decorators.cache import never_cache

from . import views

urlpatterns = [
    path("favicon.ico", never_cache(serve), {"path": "frontend/favicon.ico"}),
    path("", TemplateView.as_view(template_name="frontend/index.html")),
    path("about/", TemplateView.as_view(template_name="frontend/about.html")),
    path("cart/", TemplateView.as_view(template_name="frontend/cart.html")),
    path("catalog/", views.catalog, name="catalog"),
    path("catalog/<int:id>/", views.catalog, name="category_detail"),
    path("catalog/api/", views.catalog_api, name="catalog_api"),
    path("history-order/", TemplateView.as_view(template_name="frontend/historyorder.html")),
    path("order-detail/<int:order_id>/",views.order_page,name="order_detail",),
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
    path("api/categories/", views.categories_api, name="categories_api"),
    path("api/tags/", views.tags_api, name="tags_api"),
    path("api/banners/", views.banners_api, name="banners_api"),
    path("api/products/popular/", views.popular_products_api, name="popular_products_api"),
    path("api/products/limited/", views.limited_products_api, name="limited_products_api"),
    path("api/profile/", views.profile_api, name="profile_api"),
    path("api/profile/avatar/", views.profile_avatar_api, name="profile_avatar_api"),
    path("api/profile/password/", views.profile_password_api, name="profile_password_api"),
    path("api/sign-up/", views.sign_up_api, name="sign_up_api"),
    path("api/sign-in/", views.sign_in_api, name="sign_in_api"),
    path("api/sign-out/", views.sign_out_api, name="sign_out_api"),
    path("api/orders/", views.orders_api, name="orders_api"),
    path("api/orders/create/", views.create_order_api, name="create_order_api"),
    path("api/payment/<int:id>/", views.payment_api, name="payment_api"),
    path("api/order/<int:id>/", views.order_api, name="order_api"),
    path("sale/", TemplateView.as_view(template_name="frontend/sale.html"), name="sale"),
    path("sales/", TemplateView.as_view(template_name="frontend/sale.html"), name="sales"),
    path("api/sales/", views.sales_api, name="sales_api"),
]