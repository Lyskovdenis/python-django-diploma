from decimal import Decimal

from django.test import TestCase

from catalog.models import (
    Category,
    Product,
    ProductAttribute,
    ProductAttributeValue,
)


class CatalogAttributeOptionsApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(
            name="Options category",
            slug="options-category",
        )
        product = Product.objects.create(
            category=category,
            name="Options product",
            slug="options-product",
            price=Decimal("100.00"),
        )
        color = ProductAttribute.objects.create(
            name="\u0426\u0432\u0435\u0442",
            slug="color",
        )
        ProductAttributeValue.objects.create(
            product=product,
            attribute=color,
            value="\u0427\u0451\u0440\u043d\u044b\u0439",
        )

    def test_catalog_returns_attribute_options(self):
        response = self.client.get("/api/catalog/")

        self.assertEqual(response.status_code, 200)
        attributes = response.json()["attributes"]
        self.assertEqual(len(attributes), 1)
        self.assertEqual(attributes[0]["slug"], "color")
        self.assertEqual(
            attributes[0]["label"],
            "\u0426\u0432\u0435\u0442: \u0427\u0451\u0440\u043d\u044b\u0439",
        )
        self.assertEqual(
            attributes[0]["value"],
            "color:\u0427\u0451\u0440\u043d\u044b\u0439",
        )

    def test_attribute_filter_combines_with_options(self):
        response = self.client.get(
            "/api/catalog/?filter[attribute]=color:%D0%A7%D1%91%D1%80%D0%BD%D1%8B%D0%B9"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["items"]), 1)
