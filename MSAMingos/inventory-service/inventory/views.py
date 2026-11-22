from decimal import Decimal

from django.db import transaction
from rest_framework import generics, status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Supplier, Ingredient, PurchaseOrder
from .serializers import SupplierSerializer, IngredientSerializer, PurchaseOrderSerializer


class IngredientListView(generics.ListAPIView):
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer


class IngredientDetailView(generics.RetrieveUpdateAPIView):
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    http_method_names = ['get', 'patch', 'head', 'options']


class IngredientLowStockView(generics.ListAPIView):
    serializer_class = IngredientSerializer

    def get_queryset(self):
        from django.db.models import F
        return Ingredient.objects.filter(current_stock_qty__lt=F('reorder_level'))


class SupplierListView(generics.ListAPIView):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer


class PurchaseOrderListCreateView(generics.ListCreateAPIView):
    queryset = PurchaseOrder.objects.select_related('supplier').all()
    serializer_class = PurchaseOrderSerializer


@api_view(['POST'])
def consume_stock(request):
    """
    POST /api/ingredients/consume/
    Body: {"lines": [{"ingredient_id": 1, "quantity": "2.00"}, ...]}
    Atomically subtracts quantity from current stock. Rejects the whole
    request (deducting nothing) when any ingredient is unknown or has
    insufficient stock. Stock never goes below zero.
    """
    lines = request.data.get('lines') if isinstance(request.data, dict) else request.data
    if not isinstance(lines, list) or not lines:
        return Response({'detail': 'lines is required.'}, status=status.HTTP_400_BAD_REQUEST)

    # Normalize and validate every line before touching the database.
    prepared = []
    for line in lines:
        if not isinstance(line, dict):
            return Response({'detail': 'each line must be an object.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            ingredient_id = int(line['ingredient_id'])
            qty = Decimal(str(line['quantity']))
        except (KeyError, TypeError, ValueError) as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if qty <= 0:
            return Response({'detail': 'quantity must be positive.'}, status=status.HTTP_400_BAD_REQUEST)
        prepared.append((ingredient_id, qty))

    try:
        with transaction.atomic():
            ingredient_ids = [ingredient_id for ingredient_id, _ in prepared]
            ingredients = {
                ing.ingredient_id: ing
                for ing in Ingredient.objects.select_for_update().filter(
                    ingredient_id__in=ingredient_ids
                )
            }

            # Validate existence and sufficient stock for every line first.
            for ingredient_id, qty in prepared:
                ingredient = ingredients.get(ingredient_id)
                if ingredient is None:
                    return Response(
                        {'detail': f'Unknown ingredient_id {ingredient_id}.'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                if ingredient.current_stock_qty < qty:
                    return Response(
                        {
                            'detail': (
                                f'Insufficient stock for {ingredient.name} '
                                f'(available {ingredient.current_stock_qty}, requested {qty}).'
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            # All checks passed — deduct.
            updated = []
            for ingredient_id, qty in prepared:
                ingredient = ingredients[ingredient_id]
                ingredient.current_stock_qty -= qty
                ingredient.save(update_fields=['current_stock_qty'])
                updated.append(
                    {
                        'ingredient_id': ingredient.ingredient_id,
                        'name': ingredient.name,
                        'current_stock_qty': str(ingredient.current_stock_qty),
                    }
                )
            return Response({'updated': updated})
    except Ingredient.DoesNotExist:
        return Response({'detail': 'Unknown ingredient_id.'}, status=status.HTTP_400_BAD_REQUEST)
