from decimal import Decimal
from django.test import TestCase
from catalog.models import (
    Category,
    Product,
    ProductAttribute,
    ProductAttributeValue,
)
class ProductAttributeApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(
            name="API attribute category",
            slug="api-attribute-category",
        )
        cls.product = Product.objects.create(
            category=category,
            name="API attribute product",
            slug="api-attribute-product",
            price=Decimal("100.00"),
        )
        color = ProductAttribute.objects.create(
            name="????",
            slug="api-color",
        )
        ProductAttributeValue.objects.create(
            product=cls.product,
            attribute=color,
            value="??????",
        )
        deleted_attribute = ProductAttribute.objects.create(
            name="????????? ??????????????",
            slug="api-deleted-attribute",
        )
        ProductAttributeValue.objects.create(
            product=cls.product,
            attribute=deleted_attribute,
            value="??????? ????????",
        )
        deleted_attribute.delete()
    def test_active_attributes_are_returned(self):
        response = self.client.get(f"/api/product/{self.product.id}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["specifications"],
            [
                {
                    "name": "????",
                    "value": "??????",
                }
            ],
        )
    def test_deleted_attribute_is_not_returned(self):
        response = self.client.get(f"/api/product/{self.product.id}/")
        specifications = response.json()["specifications"]
        self.assertEqual(len(specifications), 1)
        self.assertNotIn(
            "????????? ??????????????",
            [item["name"] for item in specifications],
        )
