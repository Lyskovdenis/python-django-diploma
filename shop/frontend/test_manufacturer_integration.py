from decimal import Decimal
from django.test import TestCase
from catalog.models import Category, Manufacturer, Product
class ManufacturerOptionsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Category A",
            slug="options-category-a",
        )
        cls.other_category = Category.objects.create(
            name="Category B",
            slug="options-category-b",
        )
        cls.brand_a = Manufacturer.objects.create(
            name="Brand A",
            slug="options-brand-a",
        )
        cls.brand_b = Manufacturer.objects.create(
            name="Brand B",
            slug="options-brand-b",
        )
        for number in (1, 2):
            Product.objects.create(
                category=cls.category,
                manufacturer=cls.brand_a,
                name=f"Product A {number}",
                slug=f"options-product-a-{number}",
                price=Decimal("100.00"),
            )
        Product.objects.create(
            category=cls.other_category,
            manufacturer=cls.brand_b,
            name="Product B",
            slug="options-product-b",
            price=Decimal("200.00"),
        )
    def get_options(self, params=None):
        response = self.client.get("/api/catalog/", params or {})
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()["manufacturers"]
    def test_options_are_unique_and_category_specific(self):
        options = self.get_options({"category": self.category.pk})
        self.assertEqual(
            options,
            [{"id": self.brand_a.pk, "name": "Brand A"}],
        )
    def test_options_ignore_name_price_and_selected_manufacturer(self):
        options = self.get_options({
            "filter[manufacturer]": self.brand_a.pk,
            "filter[name]": "No matching product",
            "filter[minPrice]": "999",
        })
        self.assertEqual(
            [option["id"] for option in options],
            [self.brand_a.pk, self.brand_b.pk],
        )
    def test_deleted_manufacturers_and_products_are_excluded(self):
        self.brand_a.delete()
        Product.objects.filter(
            manufacturer=self.brand_b
        ).update(is_deleted=True)
        self.assertEqual(self.get_options(), [])
class CatalogManufacturerFixtureTests(TestCase):
    fixtures = ["catalog.json"]
    def test_fixture_restores_product_manufacturers(self):
        expected = {
            3: "demo-electronics",
            101: "demo-electronics",
            102: "demo-electronics",
            4: "demo-wear",
            6: "demo-wear",
            7: "demo-accessories",
            8: "demo-accessories",
        }
        products = Product.active.filter(
            pk__in=expected
        ).select_related("manufacturer")
        self.assertEqual(products.count(), 7)
        for product in products:
            with self.subTest(product=product.pk):
                self.assertIsNotNone(product.manufacturer_id)
                self.assertEqual(
                    product.manufacturer.slug,
                    expected[product.pk],
                )
                self.assertFalse(product.manufacturer.is_deleted)
    def test_fixture_supports_manufacturer_filter(self):
        brand = Manufacturer.active.get(slug="demo-electronics")
        response = self.client.get(
            "/api/catalog/",
            {"filter[manufacturer]": brand.pk},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["total"], 3)
        self.assertEqual(
            {item["id"] for item in data["items"]},
            {3, 101, 102},
        )
