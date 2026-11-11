from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from catalog.models import Category, Product, Review


class CatalogApiTests(TestCase):
    url = "/api/catalog/"

    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(
            name="Тестовая категория",
            slug="test-category",
        )
        cls.other_category = Category.objects.create(
            name="Другая категория",
            slug="other-category",
        )

        cls.cheap = Product.objects.create(
            category=cls.category,
            name="Наушники Pro",
            slug="test-headphones",
            price=Decimal("100.00"),
        )
        cls.expensive = Product.objects.create(
            category=cls.category,
            name="Телефон Pro",
            slug="test-phone",
            price=Decimal("300.00"),
            is_popular=True,
        )
        cls.other = Product.objects.create(
            category=cls.other_category,
            name="Рюкзак",
            slug="test-backpack",
            price=Decimal("200.00"),
        )
        cls.deleted = Product.objects.create(
            category=cls.category,
            name="Удалённый товар",
            slug="test-deleted",
            price=Decimal("50.00"),
            is_deleted=True,
            deleted_at=timezone.now(),
        )

        now = timezone.now()
        Product.objects.filter(pk=cls.cheap.pk).update(
            created_at=now - timezone.timedelta(days=2)
        )
        Product.objects.filter(pk=cls.other.pk).update(
            created_at=now - timezone.timedelta(days=1)
        )
        Product.objects.filter(pk=cls.expensive.pk).update(created_at=now)

        User = get_user_model()
        user = User.objects.create_user(username="catalog-reviewer")
        deleted_review_user = User.objects.create_user(
            username="catalog-deleted-reviewer"
        )

        Review.objects.create(
            product=cls.expensive,
            user=user,
            rating=5,
            text="Хороший тестовый товар.",
        )
        Review.objects.create(
            product=cls.cheap,
            user=deleted_review_user,
            rating=4,
            text="Этот отзыв удалён.",
            is_deleted=True,
            deleted_at=now,
        )

    def get_catalog(self, **params):
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()

    def item_ids(self, data):
        return [item["id"] for item in data["items"]]

    def test_name_filter(self):
        data = self.get_catalog(
            **{"filter[name]": "Pro", "sort": "price", "sortType": "inc"}
        )
        self.assertEqual(
            self.item_ids(data),
            [self.cheap.pk, self.expensive.pk],
        )

    def test_price_filter(self):
        data = self.get_catalog(
            **{"filter[minPrice]": "150", "filter[maxPrice]": "250"}
        )
        self.assertEqual(self.item_ids(data), [self.other.pk])

    def test_category_filter(self):
        data = self.get_catalog(
            category=self.category.pk,
            sort="price",
            sortType="inc",
        )
        self.assertEqual(
            self.item_ids(data),
            [self.cheap.pk, self.expensive.pk],
        )

    def test_price_sort_both_directions(self):
        expected = [self.cheap.pk, self.other.pk, self.expensive.pk]

        for direction, ids in (
            ("inc", expected),
            ("dec", list(reversed(expected))),
        ):
            with self.subTest(direction=direction):
                data = self.get_catalog(sort="price", sortType=direction)
                self.assertEqual(self.item_ids(data), ids)

    def test_date_sort(self):
        data = self.get_catalog(sort="date", sortType="dec")
        self.assertEqual(
            self.item_ids(data),
            [self.expensive.pk, self.other.pk, self.cheap.pk],
        )

    def test_popular_flag_sort(self):
        data = self.get_catalog(sort="rating", sortType="dec")
        self.assertEqual(data["items"][0]["id"], self.expensive.pk)

    def test_review_sort_ignores_deleted_reviews(self):
        data = self.get_catalog(sort="reviews", sortType="inc")
        self.assertEqual(
            self.item_ids(data),
            [self.cheap.pk, self.other.pk, self.expensive.pk],
        )

    def test_pagination(self):
        data = self.get_catalog(
            sort="price",
            sortType="inc",
            limit=2,
            currentPage=2,
        )
        self.assertEqual(self.item_ids(data), [self.expensive.pk])
        self.assertEqual(data["currentPage"], 2)
        self.assertEqual(data["lastPage"], 2)
        self.assertEqual(data["total"], 3)

    def test_out_of_range_page_returns_last_page(self):
        data = self.get_catalog(limit=2, currentPage=999)
        self.assertEqual(data["currentPage"], 2)
        self.assertEqual(len(data["items"]), 1)

    def test_deleted_product_is_hidden(self):
        data = self.get_catalog()
        self.assertNotIn(self.deleted.pk, self.item_ids(data))
        self.assertEqual(data["total"], 3)

    def test_products_of_deleted_category_are_hidden(self):
        Category.objects.filter(pk=self.category.pk).update(is_deleted=True)
        data = self.get_catalog()
        self.assertEqual(self.item_ids(data), [self.other.pk])

    def test_empty_result(self):
        data = self.get_catalog(**{"filter[name]": "Несуществующий товар"})
        self.assertEqual(data["items"], [])
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["currentPage"], 1)
        self.assertEqual(data["lastPage"], 1)

    def test_invalid_parameters(self):
        cases = [
            {"filter[minPrice]": "abc"},
            {"filter[minPrice]": "NaN"},
            {"filter[minPrice]": "-1"},
            {"filter[maxPrice]": "Infinity"},
            {"filter[minPrice]": "1.001"},
            {"minPrice": "500", "maxPrice": "100"},
            {"category": "abc"},
            {"category": "0"},
            {"limit": "0"},
            {"limit": "101"},
            {"currentPage": "0"},
            {"currentPage": "abc"},
            {"sort": "unknown"},
            {"sortType": "unknown"},
        ]

        for params in cases:
            with self.subTest(params=params):
                response = self.client.get(self.url, params)
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.json())

    def test_post_is_not_allowed(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response.headers["Allow"], "GET")

    def test_price_range_is_not_narrowed_by_filters(self):
        data = self.get_catalog(
            category=self.category.pk,
            **{
                "filter[name]": "\u0422\u0435\u043b\u0435\u0444\u043e\u043d",
                "filter[minPrice]": "250",
            },
        )
        self.assertEqual(self.item_ids(data), [self.expensive.pk])
        self.assertIn("priceRange", data)
        self.assertEqual(
            Decimal(data["priceRange"]["min"]),
            Decimal("100.00"),
        )
        self.assertEqual(
            Decimal(data["priceRange"]["max"]),
            Decimal("300.00"),
        )
