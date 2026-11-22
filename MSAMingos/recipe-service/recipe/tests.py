from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from recipe.models import Recipe


class RecipeApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_create_recipe_row(self):
        url = reverse("recipe-list-create")
        response = self.client.post(
            url,
            {
                "menu_item_id": 1,
                "ingredient_id": 1,
                "ingredient_name": "Cheese",
                "unit_of_measure": "Slice",
                "quantity_required": "2.00",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["menu_item_id"], 1)
        self.assertEqual(response.data["ingredient_id"], 1)
        self.assertEqual(response.data["quantity_required"], "2.00")

    def test_create_recipe_rows_bulk(self):
        url = reverse("recipe-list-create")
        response = self.client.post(
            url,
            [
                {
                    "menu_item_id": 2,
                    "ingredient_id": 1,
                    "ingredient_name": "Cheese",
                    "unit_of_measure": "Slice",
                    "quantity_required": "1.00",
                },
                {
                    "menu_item_id": 2,
                    "ingredient_id": 2,
                    "ingredient_name": "Samosa",
                    "unit_of_measure": "Piece",
                    "quantity_required": "2.00",
                },
            ],
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(response.data), 2)

    def test_list_recipes_filtered_by_menu_item(self):
        Recipe.objects.create(
            menu_item_id=1, ingredient_id=1, ingredient_name="Cheese",
            unit_of_measure="Slice", quantity_required="2.00",
        )
        Recipe.objects.create(
            menu_item_id=2, ingredient_id=3, ingredient_name="Rice",
            unit_of_measure="Cup", quantity_required="1.00",
        )
        url = reverse("recipe-list-create") + "?menu_item_id=1"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["menu_item_id"], 1)

    def test_clear_recipes_for_menu_item(self):
        Recipe.objects.create(
            menu_item_id=1, ingredient_id=1, ingredient_name="Cheese",
            unit_of_measure="Slice", quantity_required="2.00",
        )
        Recipe.objects.create(
            menu_item_id=1, ingredient_id=2, ingredient_name="Samosa",
            unit_of_measure="Piece", quantity_required="1.00",
        )
        url = reverse("recipe-clear")
        response = self.client.delete(url, {"menu_item_id": 1}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["deleted"], 2)
        self.assertEqual(Recipe.objects.filter(menu_item_id=1).count(), 0)

    def test_clear_requires_menu_item_id(self):
        url = reverse("recipe-clear")
        response = self.client.delete(url, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_recipe_row(self):
        recipe = Recipe.objects.create(
            menu_item_id=1, ingredient_id=1, ingredient_name="Cheese",
            unit_of_measure="Slice", quantity_required="2.00",
        )
        url = reverse("recipe-detail", kwargs={"pk": recipe.pk})
        response = self.client.put(
            url,
            {
                "menu_item_id": 1,
                "ingredient_id": 1,
                "ingredient_name": "Cheese",
                "unit_of_measure": "Slice",
                "quantity_required": "5.00",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["quantity_required"], "5.00")

    def test_delete_recipe_row(self):
        recipe = Recipe.objects.create(
            menu_item_id=1, ingredient_id=1, ingredient_name="Cheese",
            unit_of_measure="Slice", quantity_required="2.00",
        )
        url = reverse("recipe-detail", kwargs={"pk": recipe.pk})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Recipe.objects.count(), 0)
