from rest_framework import serializers
from .models import MenuCategory, MenuItem


class MenuCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MenuCategory
        fields = ['category_id', 'name', 'description']


class MenuItemSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = MenuItem
        fields = [
            'menu_item_id',
            'name',
            'price',
            'is_available',
            'spice_level',
            'is_vegetarian',
            'category',
            'category_name',
        ]
