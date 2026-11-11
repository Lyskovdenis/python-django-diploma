from decimal import Decimal
from django.test import TestCase
from catalog.models import Category, Manufacturer, Product
class CatalogManufacturerApiTests(TestCase):
    url = "/api/catalog/"
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Category",
            slug="manufacturer-api-category",
        )
        cls.brand_a = Manufacturer.objects.create(
            name="Brand A",
            slug="brand-a",
        )
        cls.brand_b = Manufacturer.objects.create(
            name="Brand B",
            slug="brand-b",
        )
        cls.product_a = Product.objects.create(
            category=cls.category,
            manufacturer=cls.brand_a,
            name="Phone Alpha",
            slug="manufacturer-api-alpha",
            price=Decimal("100.00"),
        )
        cls.product_b = Product.objects.create(
            category=cls.category,
            manufacturer=cls.brand_b,
            name="Phone Beta",
            slug="manufacturer-api-beta",
            price=Decimal("300.00"),
        )
        cls.no_brand = Product.objects.create(
            category=cls.category,
            name="Bag",
            slug="manufacturer-api-bag",
            price=Decimal("200.00"),
        )
    def get_catalog(self, params=None):
        response = self.client.get(self.url, params or {})
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()
    def test_filter_by_manufacturer(self):
        data = self.get_catalog({
            "filter[manufacturer]": self.brand_a.pk,
        })
        self.assertEqual(
            [item["id"] for item in data["items"]],
            [self.product_a.pk],
        )
    def test_no_filter_includes_products_without_manufacturer(self):
        data = self.get_catalog()
        self.assertEqual(
            {item["id"] for item in data["items"]},
            {self.product_a.pk, self.product_b.pk, self.no_brand.pk},
        )
    def test_empty_manufacturer_means_no_filter(self):
        data = self.get_catalog({"filter[manufacturer]": ""})
        self.assertEqual(data["total"], 3)
    def test_manufacturer_combines_with_name_and_price(self):
        data = self.get_catalog({
            "filter[manufacturer]": self.brand_a.pk,
            "filter[name]": "Phone",
            "filter[minPrice]": "150",
        })
        self.assertEqual(data["items"], [])
        self.assertEqual(data["total"], 0)
    def test_manufacturer_does_not_narrow_category_price_range(self):
        data = self.get_catalog({
            "category": self.category.pk,
            "filter[manufacturer]": self.brand_a.pk,
        })
        self.assertEqual(
            Decimal(data["priceRange"]["min"]),
            Decimal("100.00"),
        )
        self.assertEqual(
            Decimal(data["priceRange"]["max"]),
            Decimal("300.00"),
        )
    def test_invalid_manufacturers_return_400(self):
        unknown_id = max(self.brand_a.pk, self.brand_b.pk) + 1000
        for value in ("abc", "0", "-1", "1.5", str(unknown_id)):
            with self.subTest(value=value):
                response = self.client.get(
                    self.url,
                    {"filter[manufacturer]": value},
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.json())
    def test_deleted_manufacturer_returns_400(self):
        self.brand_a.delete()
        response = self.client.get(
            self.url,
            {"filter[manufacturer]": self.brand_a.pk},
        )
        self.assertEqual(response.status_code, 400)
    def test_deleting_manufacturer_does_not_hide_product_without_filter(self):
        self.brand_a.delete()
        data = self.get_catalog()
        self.assertIn(
            self.product_a.pk,
            [item["id"] for item in data["items"]],
        )
