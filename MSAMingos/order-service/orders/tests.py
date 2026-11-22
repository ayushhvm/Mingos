from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from orders.models import CustomerOrder
from orders.clients import InsufficientStock, ServiceUnavailable


ORDER_URL = "/api/orders/"


def order_detail_url(pk):
    return f"/api/orders/{pk}/"

VALID_PAYLOAD = {
    "order_type": "DINE_IN",
    "payment_mode": "ONLINE",
    "items": [
        {
            "menu_item_id": 1,
            "menu_item_name": "Cheese Bun Samosa",
            "category_name": "Snacks",
            "quantity": 1,
            "unit_price": "50.00",
        }
    ],
}

USAGE = [
    {"ingredient_id": 1, "quantity": "2.00"},
    {"ingredient_id": 2, "quantity": "1.00"},
]
INVENTORY_UPDATED = [
    {"ingredient_id": 1, "name": "Cheese", "current_stock_qty": "98.00"},
    {"ingredient_id": 2, "name": "Samosa", "current_stock_qty": "99.00"},
]


class OrderApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    @patch("orders.views.consume_stock")
    @patch("orders.views.recipe_usage_for_items")
    def test_create_order_happy_path(self, mock_usage, mock_consume):
        mock_usage.return_value = USAGE
        mock_consume.return_value = INVENTORY_UPDATED

        before = CustomerOrder.objects.count()
        response = self.client.post(ORDER_URL, VALID_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(CustomerOrder.objects.count(), before + 1)
        self.assertEqual(response.data["order_status"], "PENDING")
        self.assertEqual(response.data["total_amount"], "50.00")
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["inventory"], INVENTORY_UPDATED)
        mock_usage.assert_called_once()
        mock_consume.assert_called_once_with(USAGE)

    @patch("orders.views.consume_stock")
    @patch("orders.views.recipe_usage_for_items")
    def test_create_order_no_inventory_usage(self, mock_usage, mock_consume):
        mock_usage.return_value = []
        mock_consume.return_value = {"updated": []}

        before = CustomerOrder.objects.count()
        response = self.client.post(ORDER_URL, VALID_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(CustomerOrder.objects.count(), before + 1)
        mock_consume.assert_not_called()

    @patch("orders.views.consume_stock")
    @patch("orders.views.recipe_usage_for_items")
    def test_create_order_insufficient_stock_no_orphan(self, mock_usage, mock_consume):
        mock_usage.return_value = USAGE
        mock_consume.side_effect = InsufficientStock(
            "Insufficient stock for Cheese (available 5.00, requested 2000.00)."
        )

        before = CustomerOrder.objects.count()
        response = self.client.post(ORDER_URL, VALID_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(CustomerOrder.objects.count(), before)
        self.assertIn("insufficient", response.data["detail"].lower())
        mock_consume.assert_called_once_with(USAGE)

    @patch("orders.views.consume_stock")
    @patch("orders.views.recipe_usage_for_items")
    def test_create_order_inventory_down_returns_502(self, mock_usage, mock_consume):
        mock_usage.return_value = USAGE
        mock_consume.side_effect = ServiceUnavailable("inventory service is unavailable")

        before = CustomerOrder.objects.count()
        response = self.client.post(ORDER_URL, VALID_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertEqual(CustomerOrder.objects.count(), before)
        self.assertIn("unavailable", response.data["detail"].lower())

    @patch("orders.views.consume_stock")
    @patch("orders.views.recipe_usage_for_items")
    def test_create_order_recipe_down_still_creates_order(self, mock_usage, mock_consume):
        """Recipe-service failure is best-effort; order still created with no inventory deduction."""
        mock_usage.side_effect = ServiceUnavailable("recipe service is unavailable")
        mock_consume.return_value = {"updated": []}

        before = CustomerOrder.objects.count()
        response = self.client.post(ORDER_URL, VALID_PAYLOAD, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(CustomerOrder.objects.count(), before + 1)
        self.assertEqual(response.data["inventory"], [])

    def test_create_order_validation_errors(self):
        response = self.client.post(ORDER_URL, {"order_type": "DINE_IN", "items": []}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_orders(self):
        CustomerOrder.objects.create(
            order_type="DINE_IN", payment_mode="ONLINE", total_amount=Decimal("50.00")
        )
        response = self.client.get(ORDER_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_retrieve_order(self):
        order = CustomerOrder.objects.create(
            order_type="DINE_IN", payment_mode="ONLINE", total_amount=Decimal("50.00")
        )
        url = order_detail_url(order.order_id)
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["order_id"], order.order_id)
