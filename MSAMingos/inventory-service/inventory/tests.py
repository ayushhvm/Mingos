from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from inventory.models import Ingredient


class IngredientApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.cheese = Ingredient.objects.create(
            name="Cheese",
            unit_of_measure="Slice",
            current_stock_qty=Decimal("100.00"),
            safety_stock_qty=Decimal("50.00"),
            reorder_level=Decimal("10.00"),
            is_perishable=False,
            status="in stock",
        )
        self.samosa = Ingredient.objects.create(
            name="Samosa",
            unit_of_measure="Piece",
            current_stock_qty=Decimal("5.00"),  # below reorder_level
            safety_stock_qty=Decimal("20.00"),
            reorder_level=Decimal("8.00"),
            is_perishable=False,
            status="in stock",
        )

    def test_list_ingredients(self):
        url = reverse("ingredient-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 2)

    def test_low_stock_query(self):
        url = reverse("ingredient-low-stock")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = {item["ingredient_id"] for item in response.data}
        self.assertIn(self.samosa.ingredient_id, ids)
        self.assertNotIn(self.cheese.ingredient_id, ids)

    def test_consume_stock_atomic(self):
        url = reverse("ingredient-consume")
        before = Ingredient.objects.get(pk=self.cheese.ingredient_id).current_stock_qty
        response = self.client.post(
            url,
            {"lines": [{"ingredient_id": self.cheese.ingredient_id, "quantity": "2.00"}]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["updated"]), 1)
        after = Ingredient.objects.get(pk=self.cheese.ingredient_id).current_stock_qty
        self.assertEqual(after, before - Decimal("2.00"))

    def test_consume_stock_multiple_lines(self):
        url = reverse("ingredient-consume")
        response = self.client.post(
            url,
            {
                "lines": [
                    {"ingredient_id": self.cheese.ingredient_id, "quantity": "1.00"},
                    {"ingredient_id": self.samosa.ingredient_id, "quantity": "2.00"},
                ]
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["updated"]), 2)

    def test_consume_stock_unknown_ingredient(self):
        url = reverse("ingredient-consume")
        response = self.client.post(
            url,
            {"lines": [{"ingredient_id": 999999, "quantity": "1.00"}]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_consume_stock_insufficient_stock_rejected(self):
        url = reverse("ingredient-consume")
        # samosa has only 5.00; request 100.00
        before = Ingredient.objects.get(pk=self.samosa.ingredient_id).current_stock_qty
        response = self.client.post(
            url,
            {"lines": [{"ingredient_id": self.samosa.ingredient_id, "quantity": "100.00"}]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("insufficient", response.data["detail"].lower())
        after = Ingredient.objects.get(pk=self.samosa.ingredient_id).current_stock_qty
        self.assertEqual(after, before)

    def test_consume_stock_all_or_nothing(self):
        """When one line has insufficient stock, nothing is deducted."""
        url = reverse("ingredient-consume")
        cheese_before = Ingredient.objects.get(pk=self.cheese.ingredient_id).current_stock_qty
        samosa_before = Ingredient.objects.get(pk=self.samosa.ingredient_id).current_stock_qty
        response = self.client.post(
            url,
            {
                "lines": [
                    {"ingredient_id": self.cheese.ingredient_id, "quantity": "1.00"},
                    {"ingredient_id": self.samosa.ingredient_id, "quantity": "100.00"},  # insufficient
                ]
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            Ingredient.objects.get(pk=self.cheese.ingredient_id).current_stock_qty,
            cheese_before,
        )
        self.assertEqual(
            Ingredient.objects.get(pk=self.samosa.ingredient_id).current_stock_qty,
            samosa_before,
        )

    def test_consume_stock_empty_lines(self):
        url = reverse("ingredient-consume")
        response = self.client.post(url, {"lines": []}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
