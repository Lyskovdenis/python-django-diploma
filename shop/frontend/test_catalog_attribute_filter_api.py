from decimal import Decimal
from django.test import TestCase
from catalog.models import (
    Category,
    Product,
    ProductAttribute,
    ProductAttributeValue,
)
class CatalogAttributeFilterApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(
            name="Attribute filter category",
            slug="attribute-filter-category",
        )
        cls.black_product = Product.objects.create(
            category=category,
            name="Black product",
            slug="attribute-filter-black-product",
            price=Decimal("100.00"),
        )
        cls.white_product = Product.objects.create(
            category=category,
            name="White product",
            slug="attribute-filter-white-product",
            price=Decimal("200.00"),
        )
        color = ProductAttribute.objects.create(
            name="\u0426\u0432\u0435\u0442",
            slug="color",
        )
        ProductAttributeValue.objects.create(
            product=cls.black_product,
            attribute=color,
            value="\u0427\u0451\u0440\u043d\u044b\u0439",
        )
        ProductAttributeValue.objects.create(
            product=cls.white_product,
            attribute=color,
            value="\u0411\u0435\u043b\u044b\u0439",
        )
    def get_ids(self, query):
        response = self.client.get(f"/api/catalog/?{query}")
        self.assertEqual(response.status_code, 200)
        return [item["id"] for item in response.json()["items"]]
    def test_filter_by_attribute_value(self):
        self.assertEqual(
            self.get_ids(
                "filter[attribute]=color:%D0%A7%D1%91%D1%80%D0%BD%D1%8B%D0%B9"
            ),
            [self.black_product.id],
        )
    def test_unknown_attribute_returns_400(self):
        response = self.client.get(
            "/api/catalog/?filter[attribute]=unknown:Value"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json())
    def test_invalid_format_returns_400(self):
        response = self.client.get(
            "/api/catalog/?filter[attribute]=color"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json())
    def test_no_filter_returns_all_products(self):
        self.assertEqual(
            set(self.get_ids("")),
            {self.black_product.id, self.white_product.id},
        )
