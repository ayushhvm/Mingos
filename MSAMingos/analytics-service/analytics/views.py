import requests
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response


TIMEOUT = 5  # seconds per downstream call


def fetch(url):
    """Fetch JSON from url; return None on any error."""
    try:
        resp = requests.get(url, timeout=TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


class DashboardView(APIView):
    """
    GET /api/analytics/dashboard/
    Aggregates data from order-service, menu-service and inventory-service.
    Always returns 200 with whatever data is available.
    """

    def get(self, request):
        svc = settings.SERVICE_URLS

        # --- order-service calls ---
        stats = fetch(f"{svc['orders']}/api/orders/stats/") or {}
        daily_sales = fetch(f"{svc['orders']}/api/orders/daily-sales/") or []
        top_items = fetch(f"{svc['orders']}/api/orders/top-items/") or []
        category_sales = fetch(f"{svc['orders']}/api/orders/category-sales/") or []

        # --- menu-service call ---
        menu_items = fetch(f"{svc['menu']}/api/menu-items/") or []

        # --- inventory-service call ---
        low_stock = fetch(f"{svc['inventory']}/api/ingredients/low-stock/") or []

        # Build daily chart arrays
        daily_labels = [d.get('date', '') for d in daily_sales] if isinstance(daily_sales, list) else []
        daily_totals = [float(d.get('total_sales', 0)) for d in daily_sales] if isinstance(daily_sales, list) else []

        # Build top-items arrays
        if isinstance(top_items, list):
            top_items_labels = [item.get('name', item.get('menu_item_name', '')) for item in top_items]
            top_items_sales = [float(item.get('total_sales', item.get('quantity', 0))) for item in top_items]
        else:
            top_items_labels = []
            top_items_sales = []

        # Build category arrays
        if isinstance(category_sales, list):
            category_labels = [c.get('category', c.get('name', '')) for c in category_sales]
            category_values = [float(c.get('total_sales', c.get('value', 0))) for c in category_sales]
        else:
            category_labels = []
            category_values = []

        return Response({
            'total_revenue': float(stats.get('total_revenue', 0)),
            'total_orders': int(stats.get('total_orders', 0)),
            'total_menu_items': len(menu_items) if isinstance(menu_items, list) else 0,
            'low_stock_count': len(low_stock) if isinstance(low_stock, list) else 0,
            'daily_labels': daily_labels,
            'daily_totals': daily_totals,
            'top_items_labels': top_items_labels,
            'top_items_sales': top_items_sales,
            'category_labels': category_labels,
            'category_values': category_values,
        })


class SalesView(APIView):
    """
    GET /api/analytics/sales/
    Returns sales data from order-service.
    """

    def get(self, request):
        svc = settings.SERVICE_URLS

        daily_sales = fetch(f"{svc['orders']}/api/orders/daily-sales/") or []
        top_items = fetch(f"{svc['orders']}/api/orders/top-items/") or []

        daily_labels = [d.get('date', '') for d in daily_sales] if isinstance(daily_sales, list) else []
        daily_totals = [float(d.get('total_sales', 0)) for d in daily_sales] if isinstance(daily_sales, list) else []

        return Response({
            'daily_labels': daily_labels,
            'daily_totals': daily_totals,
            'top_items': top_items if isinstance(top_items, list) else [],
        })


class InventoryView(APIView):
    """
    GET /api/analytics/inventory/
    Returns inventory data from inventory-service.
    """

    def get(self, request):
        svc = settings.SERVICE_URLS

        low_stock = fetch(f"{svc['inventory']}/api/ingredients/low-stock/") or []
        recent_pos = fetch(f"{svc['inventory']}/api/purchase-orders/") or []

        return Response({
            'low_stock': low_stock if isinstance(low_stock, list) else [],
            'recent_pos': recent_pos if isinstance(recent_pos, list) else [],
        })
