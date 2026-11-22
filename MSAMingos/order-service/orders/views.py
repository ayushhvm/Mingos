import logging

from datetime import timedelta

from django.db import transaction
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

logger = logging.getLogger(__name__)

from .clients import (
    InsufficientStock,
    ServiceUnavailable,
    consume_stock,
    recipe_usage_for_items,
)
from .models import CustomerOrder, OrderItem
from .serializers import (
    CustomerOrderCreateSerializer,
    CustomerOrderSerializer,
    OrderStatusUpdateSerializer,
)


def _order_payload(request):
    """Accept either `items` or `lines` from the gateway."""
    data = request.data
    if hasattr(data, 'copy'):
        payload = data.copy()
    else:
        payload = dict(data)
    if 'items' not in payload and 'lines' in payload:
        payload['items'] = payload['lines']
    return payload


@api_view(['GET', 'POST'])
def order_list_create(request):
    """
    GET  /api/orders/  — list orders (most recent first, limit=20)
    POST /api/orders/  — create an order, then deduct recipe ingredients
    """
    if request.method == 'GET':
        orders = CustomerOrder.objects.prefetch_related('items').order_by('-order_datetime')[:20]
        serializer = CustomerOrderSerializer(orders, many=True)
        return Response(serializer.data)

    serializer = CustomerOrderCreateSerializer(data=_order_payload(request))
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # Validate and deduct inventory BEFORE committing the order so a failed
    # stock deduction never leaves an orphaned/invalid order behind.
    items = serializer.validated_data.get('items') or []
    try:
        usage = recipe_usage_for_items(items)
    except ServiceUnavailable as exc:
        # Recipe-service failure is best-effort: still create the order,
        # just with no inventory deduction.
        logger.warning("Recipe lookup failed: %s", exc)
        usage = []
    inventory = None
    if usage:
        try:
            inventory = consume_stock(usage)
        except InsufficientStock as exc:
            return Response(
                {'detail': f'Cannot place order: {exc}'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except ServiceUnavailable as exc:
            return Response(
                {'detail': f'Cannot place order: inventory service unavailable ({exc})'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

    try:
        with transaction.atomic():
            order = serializer.save()
    except Exception as exc:
        logger.exception("Order creation failed after successful stock deduction")
        return Response(
            {'detail': f'Order could not be created: {exc}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    out = CustomerOrderSerializer(order)
    body = out.data
    body['inventory'] = inventory or []
    return Response(body, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def order_detail(request, pk):
    """GET /api/orders/<id>/"""
    try:
        order = CustomerOrder.objects.prefetch_related('items').get(pk=pk)
    except CustomerOrder.DoesNotExist:
        return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
    serializer = CustomerOrderSerializer(order)
    return Response(serializer.data)


@api_view(['PATCH'])
def order_status_update(request, pk):
    """PATCH /api/orders/<id>/status/"""
    try:
        order = CustomerOrder.objects.get(pk=pk)
    except CustomerOrder.DoesNotExist:
        return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)

    serializer = OrderStatusUpdateSerializer(data=request.data)
    if serializer.is_valid():
        order.order_status = serializer.validated_data['order_status']
        order.save(update_fields=['order_status'])
        out = CustomerOrderSerializer(order)
        return Response(out.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def order_stats(request):
    """GET /api/orders/stats/ — {total_orders, total_revenue}"""
    agg = CustomerOrder.objects.aggregate(
        total_orders=Count('order_id'),
        total_revenue=Sum('total_amount'),
    )
    return Response({
        'total_orders': agg['total_orders'] or 0,
        'total_revenue': float(agg['total_revenue'] or 0),
    })


@api_view(['GET'])
def order_daily_sales(request):
    """GET /api/orders/daily-sales/ — last 7 days of {date, total, total_sales, order_count}"""
    today = timezone.localdate()
    start = today - timedelta(days=6)
    rows = (
        CustomerOrder.objects
        .filter(order_datetime__date__gte=start)
        .annotate(day=TruncDate('order_datetime'))
        .values('day')
        .annotate(total_sales=Sum('total_amount'), order_count=Count('order_id'))
        .order_by('day')
    )
    by_day = {r['day']: r for r in rows}
    data = []
    for offset in range(7):
        day = start + timedelta(days=offset)
        row = by_day.get(day)
        total = float(row['total_sales'] or 0) if row else 0
        data.append({
            'date': day.strftime('%d %b'),
            'total': total,
            'total_sales': total,
            'order_count': row['order_count'] if row else 0,
        })
    return Response(data)


@api_view(['GET'])
def order_top_items(request):
    """GET /api/orders/top-items/?limit=10"""
    try:
        limit = int(request.query_params.get('limit', 10))
    except ValueError:
        limit = 10
    limit = max(1, min(limit, 50))
    rows = (
        OrderItem.objects
        .values('menu_item_name')
        .annotate(total_qty=Sum('quantity'), total_sales=Sum('line_amount'))
        .order_by('-total_sales')[:limit]
    )
    return Response([
        {
            'menu_item__name': row['menu_item_name'],
            'menu_item_name': row['menu_item_name'],
            'name': row['menu_item_name'],
            'total_qty': row['total_qty'] or 0,
            'total_sales': float(row['total_sales'] or 0),
        }
        for row in rows
    ])


@api_view(['GET'])
def order_category_revenue(request):
    """GET /api/orders/category-revenue/ and /api/orders/category-sales/"""
    rows = (
        OrderItem.objects
        .values('category_name')
        .annotate(total_sales=Sum('line_amount'))
        .order_by('-total_sales')
    )
    return Response([
        {
            'label': row['category_name'] or 'Uncategorized',
            'category': row['category_name'] or 'Uncategorized',
            'value': float(row['total_sales'] or 0),
            'total_sales': float(row['total_sales'] or 0),
        }
        for row in rows
    ])
