from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from catalog.models import (
    Category,
    Product,
    ProductAttribute,
    ProductAttributeValue,
)
class ProductAttributeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(
            name="Attribute category",
            slug="attribute-test-category",
        )
        cls.product = Product.objects.create(
            category=category,
            name="Attribute product",
            slug="attribute-test-product",
            price=Decimal("100.00"),
        )
        cls.attribute = ProductAttribute.objects.create(
            name="Color",
            slug="attribute-test-color",
        )
        cls.attribute_value = ProductAttributeValue.objects.create(
            product=cls.product,
            attribute=cls.attribute,
            value="Black",
        )
    def test_duplicate_active_value_is_rejected_by_database(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ProductAttributeValue.objects.create(
                    product=self.product,
                    attribute=self.attribute,
                    value="White",
                )
    def test_value_can_be_replaced_after_soft_delete(self):
        old_id = self.attribute_value.pk
        self.attribute_value.delete()
        replacement = ProductAttributeValue.objects.create(
            product=self.product,
            attribute=self.attribute,
            value="White",
        )
        self.assertNotEqual(replacement.pk, old_id)
        self.assertTrue(
            ProductAttributeValue.objects.filter(
                pk=old_id,
                is_deleted=True,
            ).exists()
        )
        self.assertEqual(
            ProductAttributeValue.active.filter(
                product=self.product,
                attribute=self.attribute,
            ).count(),
            1,
        )
    def test_blank_value_fails_validation(self):
        self.attribute_value.value = "   "
        with self.assertRaises(ValidationError) as error:
            self.attribute_value.full_clean()
        self.assertIn("value", error.exception.message_dict)
    def test_value_is_trimmed_during_validation(self):
        self.attribute_value.value = "  Black  "
        self.attribute_value.full_clean()
        self.assertEqual(self.attribute_value.value, "Black")
    def test_attribute_instance_delete_is_soft(self):
        self.attribute.delete()
        self.attribute.refresh_from_db()
        self.assertTrue(self.attribute.is_deleted)
        self.assertIsNotNone(self.attribute.deleted_at)
        self.assertFalse(
            ProductAttribute.active.filter(pk=self.attribute.pk).exists()
        )
        self.assertTrue(
            ProductAttribute.objects.filter(pk=self.attribute.pk).exists()
        )
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_deleted)
        self.assertTrue(
            ProductAttributeValue.objects.filter(
                pk=self.attribute_value.pk,
            ).exists()
        )
    def test_attribute_queryset_delete_is_soft(self):
        count, details = ProductAttribute.objects.filter(
            pk=self.attribute.pk
        ).delete()
        self.assertEqual(count, 1)
        self.assertEqual(details, {"catalog.ProductAttribute": 1})
        self.assertTrue(
            ProductAttribute.objects.filter(
                pk=self.attribute.pk,
                is_deleted=True,
            ).exists()
        )
    def test_value_instance_delete_is_soft(self):
        self.attribute_value.delete()
        self.attribute_value.refresh_from_db()
        self.assertTrue(self.attribute_value.is_deleted)
        self.assertIsNotNone(self.attribute_value.deleted_at)
        self.assertFalse(
            ProductAttributeValue.active.filter(
                pk=self.attribute_value.pk,
            ).exists()
        )
    def test_value_queryset_delete_is_soft(self):
        count, details = ProductAttributeValue.objects.filter(
            pk=self.attribute_value.pk
        ).delete()
        self.assertEqual(count, 1)
        self.assertEqual(details, {"catalog.ProductAttributeValue": 1})
        self.assertTrue(
            ProductAttributeValue.objects.filter(
                pk=self.attribute_value.pk,
                is_deleted=True,
            ).exists()
        )
