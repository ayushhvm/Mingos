from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from menu.models import MenuCategory, MenuItem


class MenuApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.category = MenuCategory.objects.create(
            name="Snacks", description="Fried snacks"
        )
        self.item = MenuItem.objects.create(
            name="Cheese Bun Samosa",
            price="50.00",
            is_available=True,
            spice_level="Low",
            is_vegetarian=True,
            category=self.category,
        )

    def test_list_menu_items(self):
        url = reverse("menuitem-list-create")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_list_categories(self):
        url = reverse("category-list")
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_retrieve_menu_item(self):
        url = reverse("menuitem-detail", kwargs={"menu_item_id": self.item.menu_item_id})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["menu_item_id"], self.item.menu_item_id)
        self.assertEqual(response.data["name"], self.item.name)

    def test_filter_by_category(self):
        url = reverse("menuitem-list-create") + f"?category={self.category.category_id}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for item in response.data:
            self.assertEqual(item["category"], self.category.category_id)
