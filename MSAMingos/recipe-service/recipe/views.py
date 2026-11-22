import logging

import requests
from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Recipe
from .serializers import RecipeSerializer

logger = logging.getLogger(__name__)


def _fill_ingredient(row):
    """Copy ingredient name and unit from inventory-service when the client omits them."""
    data = dict(row)
    if data.get('ingredient_name') and data.get('unit_of_measure'):
        return data
    ingredient_id = data.get('ingredient_id')
    try:
        url = f"{settings.SERVICE_URLS['inventory']}/api/ingredients/{ingredient_id}/"
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        ingredient = response.json()
        data['ingredient_name'] = data.get('ingredient_name') or ingredient.get('name') or ''
        data['unit_of_measure'] = data.get('unit_of_measure') or ingredient.get('unit_of_measure') or ''
    except Exception as exc:
        logger.warning("Ingredient lookup failed for %s: %s", ingredient_id, exc)
        data.setdefault('ingredient_name', f"Ingredient {ingredient_id}")
        data.setdefault('unit_of_measure', '')
    return data


class RecipeListCreateView(APIView):
    """
    GET  /api/recipes/?menu_item_id=<id>  — list ingredients for a menu item
    POST /api/recipes/                     — add one row, or a list of rows
    """

    def get(self, request):
        menu_item_id = request.query_params.get('menu_item_id')
        if menu_item_id is not None:
            queryset = Recipe.objects.filter(menu_item_id=menu_item_id)
        else:
            queryset = Recipe.objects.all()
        serializer = RecipeSerializer(queryset, many=True)
        return Response(serializer.data)

    def post(self, request):
        incoming = request.data
        many = isinstance(incoming, list)
        rows = incoming if many else [incoming]
        filled = [_fill_ingredient(row) for row in rows]
        serializer = RecipeSerializer(data=filled, many=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            serializer.save()
        if many:
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.data[0], status=status.HTTP_201_CREATED)


class RecipeDetailView(APIView):
    """
    PUT    /api/recipes/<id>/  — update a recipe row
    DELETE /api/recipes/<id>/  — remove an ingredient from a recipe
    """

    def get_object(self, pk):
        return get_object_or_404(Recipe, pk=pk)

    def put(self, request, pk):
        recipe = self.get_object(pk)
        serializer = RecipeSerializer(recipe, data=_fill_ingredient(request.data))
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        recipe = self.get_object(pk)
        recipe.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RecipeClearView(APIView):
    """
    POST or DELETE /api/recipes/clear/  — delete every row for a menu item
    """

    def delete(self, request):
        return self._clear(request)

    def post(self, request):
        return self._clear(request)

    def _clear(self, request):
        menu_item_id = request.query_params.get('menu_item_id') or (request.data or {}).get('menu_item_id')
        if not menu_item_id:
            return Response(
                {'error': 'menu_item_id query parameter or body field is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        deleted_count, _ = Recipe.objects.filter(menu_item_id=menu_item_id).delete()
        return Response({'deleted': deleted_count}, status=status.HTTP_200_OK)
