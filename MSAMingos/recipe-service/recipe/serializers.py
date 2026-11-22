from rest_framework import serializers
from .models import Recipe


class RecipeSerializer(serializers.ModelSerializer):
    ingredient_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    unit_of_measure = serializers.CharField(max_length=20, required=False, allow_blank=True)

    class Meta:
        model = Recipe
        fields = [
            'id',
            'menu_item_id',
            'ingredient_id',
            'ingredient_name',
            'unit_of_measure',
            'quantity_required',
        ]
