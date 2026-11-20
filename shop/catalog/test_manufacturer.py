from decimal import Decimal

from django.test import TestCase

from catalog.models import Category, Manufacturer, Product


class ManufacturerTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manufacturer = Manufacturer.objects.create(
            name="Test Brand",
            slug="test-brand",
        )
        cls.category = Category.objects.create(
            name="Test category",
            slug="manufacturer-test-category",
        )
        cls.product = Product.objects.create(
            category=cls.category,
            manufacturer=cls.manufacturer,
            name="Test product",
            slug="manufacturer-test-product",
            price=Decimal("100.00"),
        )

    def test_product_can_have_no_manufacturer(self):
        self.product.manufacturer = None
        self.product.full_clean()
        self.product.save()
        self.product.refresh_from_db()
        self.assertIsNone(self.product.manufacturer_id)

    def test_instance_delete_is_soft(self):
        self.manufacturer.delete()

        self.assertTrue(
            Manufacturer.objects.filter(pk=self.manufacturer.pk).exists()
        )
        self.assertFalse(
            Manufacturer.active.filter(pk=self.manufacturer.pk).exists()
        )
        self.manufacturer.refresh_from_db()
        self.assertTrue(self.manufacturer.is_deleted)
        self.assertIsNotNone(self.manufacturer.deleted_at)

    def test_queryset_delete_is_soft(self):
        count, details = Manufacturer.objects.filter(
            pk=self.manufacturer.pk
        ).delete()

        self.assertEqual(count, 1)
        self.assertEqual(details, {"catalog.Manufacturer": 1})
        self.assertTrue(
            Manufacturer.objects.filter(
                pk=self.manufacturer.pk,
                is_deleted=True,
            ).exists()
        )

    def test_delete_preserves_product_and_relation(self):
        manufacturer_id = self.manufacturer.pk
        self.manufacturer.delete()

        self.product.refresh_from_db()
        self.assertFalse(self.product.is_deleted)
        self.assertEqual(self.product.manufacturer_id, manufacturer_id)

    def test_repeated_delete_does_not_change_timestamp(self):
        self.manufacturer.delete()
        deleted_at = self.manufacturer.deleted_at

        count, _ = Manufacturer.objects.filter(
            pk=self.manufacturer.pk
        ).delete()

        self.manufacturer.refresh_from_db()
        self.assertEqual(count, 0)
        self.assertEqual(self.manufacturer.deleted_at, deleted_at)