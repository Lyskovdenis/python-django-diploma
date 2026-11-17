import json

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from catalog.models import Category, Cart, CartItem, Order, Product


class OrderFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="buyer",
            password="test-password-123",
        )
        self.other_user = User.objects.create_user(
            username="other",
            password="test-password-123",
        )

        self.category = Category.objects.create(
            name="Электроника",
            slug="elektronika",
        )
        self.product = Product.objects.create(
            category=self.category,
            name="Смартфон Pro X",
            slug="smartfon-pro-x",
            price="19999.00",
        )

        self.cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(
            cart=self.cart,
            product=self.product,
            count=2,
        )

        self.client.force_login(self.user)

    def test_create_order_creates_draft(self):
        response = self.client.post(
            reverse("create_order_api"),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertIn("orderId", response.json())

        order = Order.objects.get(pk=response.json()["orderId"])
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.status, Order.STATUS_DRAFT)
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.total_cost, 39998.00)

        cart_item = CartItem.objects.get(cart=self.cart)
        self.assertTrue(cart_item.is_deleted)
        self.assertIsNotNone(cart_item.deleted_at)

    def test_confirm_order_saves_data_and_sets_new_status(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_DRAFT,
        )

        response = self.client.post(
            reverse("order_api", args=[order.id]),
            data=json.dumps({
                "fullName": "Иван Иванов",
                "phone": "+79990000000",
                "email": "buyer@example.com",
                "deliveryType": "ordinary",
                "city": "Москва",
                "address": "ул. Ленина, 1",
                "paymentType": "online",
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)

        order.refresh_from_db()
        self.assertEqual(order.full_name, "Иван Иванов")
        self.assertEqual(order.status, Order.STATUS_NEW)

    def test_confirm_order_returns_validation_errors(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_DRAFT,
        )

        response = self.client.post(
            reverse("order_api", args=[order.id]),
            data=json.dumps({}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("errors", response.json())

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_DRAFT)

    def test_payment_marks_order_paid(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_NEW,
        )

        response = self.client.post(
            reverse("payment_api", args=[order.id]),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_PAID)

    def test_payment_rejects_draft_order(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_DRAFT,
        )

        response = self.client.post(
            reverse("payment_api", args=[order.id]),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_DRAFT)

    def test_payment_rejects_already_paid_order(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_PAID,
        )

        response = self.client.post(
            reverse("payment_api", args=[order.id]),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

    def test_other_user_cannot_access_order(self):
        order = Order.objects.create(
            user=self.user,
            status=Order.STATUS_NEW,
        )

        self.client.force_login(self.other_user)

        response = self.client.get(
            reverse("order_api", args=[order.id]),
        )

        self.assertEqual(response.status_code, 404)

    def test_order_history_excludes_drafts(self):
        Order.objects.create(
            user=self.user,
            status=Order.STATUS_DRAFT,
        )
        Order.objects.create(
            user=self.user,
            status=Order.STATUS_NEW,
        )

        response = self.client.get(
            reverse("orders_api"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)