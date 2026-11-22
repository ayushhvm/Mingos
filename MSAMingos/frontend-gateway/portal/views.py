"""
portal/views.py

All HTML-rendering views for the frontend-gateway.
Each view calls backend microservices via requests and renders a template.
"""
import json
import logging

import requests
from django.conf import settings
from django.shortcuts import render, redirect

logger = logging.getLogger(__name__)

SERVICES = settings.SERVICE_URLS
TIMEOUT = 5  # seconds


def _get(url, params=None):
    """Safe GET wrapper — returns parsed JSON or None on error."""
    try:
        r = requests.get(url, params=params, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        logger.warning("Service call failed: GET %s — %s", url, exc)
        return None


def _post(url, data=None, json_data=None):
    """Safe POST wrapper — returns parsed JSON or None on error."""
    try:
        r = requests.post(url, data=data, json=json_data, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception as exc:
        logger.warning("Service call failed: POST %s — %s", url, exc)
        return None


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

def dashboard(request):
    """GET /  — aggregate KPIs from several services."""
    menu_base = SERVICES['menu']
    inv_base = SERVICES['inventory']
    orders_base = SERVICES['orders']

    # --- order stats ---
    stats = _get(f"{orders_base}/api/orders/stats/") or {}
    total_revenue = stats.get('total_revenue', 0)
    total_orders = stats.get('total_orders', 0)

    # --- daily sales (last 7 days) ---
    daily_data = _get(f"{orders_base}/api/orders/daily-sales/") or []
    daily_labels = [row.get('date', '') for row in daily_data]
    daily_totals = [float(row.get('total', row.get('total_sales', 0)) or 0) for row in daily_data]

    # --- top items ---
    top_items_data = _get(f"{orders_base}/api/orders/top-items/") or []
    top_items_labels = [
        row.get('menu_item__name') or row.get('menu_item_name') or row.get('name', '')
        for row in top_items_data[:5]
    ]
    top_items_sales = [float(row.get('total_sales', 0) or 0) for row in top_items_data[:5]]

    # --- category revenue ---
    cat_revenue = _get(f"{orders_base}/api/orders/category-revenue/") or []
    category_data = [{
        'label': row.get('label') or row.get('category') or '',
        'value': float(row.get('value', row.get('total_sales', row.get('revenue', 0))) or 0),
    } for row in cat_revenue]
    category_labels = [d['label'] for d in category_data]
    category_values = [float(d['value']) for d in category_data]

    # --- menu item count ---
    menu_items = _get(f"{menu_base}/api/menu-items/") or []
    total_menu_items = len(menu_items) if isinstance(menu_items, list) else menu_items.get('count', 0)

    # --- low stock count ---
    low_stock = _get(f"{inv_base}/api/ingredients/low-stock/") or []
    low_stock_count = len(low_stock) if isinstance(low_stock, list) else 0

    ctx = {
        'total_revenue': total_revenue,
        'total_orders': total_orders,
        'total_menu_items': total_menu_items,
        'low_stock_count': low_stock_count,
        'daily_labels_json': json.dumps(daily_labels),
        'daily_totals_json': json.dumps(daily_totals),
        'top_items_labels_json': json.dumps(top_items_labels),
        'top_items_sales_json': json.dumps(top_items_sales),
        'category_data': category_data,
        'category_labels_json': json.dumps(category_labels),
        'category_values_json': json.dumps(category_values),
    }
    return render(request, 'mingos/dashboard.html', ctx)


# ---------------------------------------------------------------------------
# Sales analytics
# ---------------------------------------------------------------------------

def sales_analytics(request):
    """GET /analytics/sales/"""
    orders_base = SERVICES['orders']

    daily_data = _get(f"{orders_base}/api/orders/daily-sales/") or []
    daily_labels = [row.get('date', '') for row in daily_data]
    daily_totals = [float(row.get('total', row.get('total_sales', 0)) or 0) for row in daily_data]

    top_items = _get(f"{orders_base}/api/orders/top-items/") or []

    ctx = {
        'daily_labels_json': json.dumps(daily_labels),
        'daily_totals_json': json.dumps(daily_totals),
        'top_items': top_items,
    }
    return render(request, 'mingos/sales_analytics.html', ctx)


# ---------------------------------------------------------------------------
# Inventory analytics
# ---------------------------------------------------------------------------

def inventory_analytics(request):
    """GET /analytics/inventory/"""
    inv_base = SERVICES['inventory']

    low_stock = _get(f"{inv_base}/api/ingredients/low-stock/") or []
    purchase_orders_data = _get(f"{inv_base}/api/purchase-orders/") or []

    # Normalise PO list — may be paginated dict or plain list
    if isinstance(purchase_orders_data, dict):
        recent_pos = purchase_orders_data.get('results', [])
    else:
        recent_pos = purchase_orders_data

    for po in recent_pos:
        supplier = po.get('supplier')
        if isinstance(supplier, dict):
            name = supplier.get('name', '—')
        else:
            name = po.get('supplier_name') or '—'
        po['supplier'] = type('S', (), {'name': name})()

    ctx = {
        'low_stock': low_stock,
        'recent_pos': recent_pos,
    }
    return render(request, 'mingos/inventory_analytics.html', ctx)


# ---------------------------------------------------------------------------
# Menu list
# ---------------------------------------------------------------------------

def _build_category_tree(categories, items):
    """
    Attach items to their category so templates can iterate
    category.items.all() — we fake .all() with a simple object.
    """
    item_map = {}
    for item in items:
        cat_id = item.get('category') or item.get('category_id')
        item_map.setdefault(cat_id, []).append(item)

    result = []
    for cat in categories:
        cid = cat.get('category_id') or cat.get('id')
        cat_items = item_map.get(cid, [])
        # Attach a fake `.all()` callable so the template works unchanged
        cat['items'] = type('QS', (), {'all': lambda self, _items=cat_items: _items})()
        result.append(cat)
    return result


def menu_list(request):
    """GET /menu/"""
    menu_base = SERVICES['menu']

    categories_raw = _get(f"{menu_base}/api/categories/") or []
    items_raw = _get(f"{menu_base}/api/menu-items/") or []

    # Normalise paginated responses
    if isinstance(categories_raw, dict):
        categories_raw = categories_raw.get('results', [])
    if isinstance(items_raw, dict):
        items_raw = items_raw.get('results', [])

    categories = _build_category_tree(categories_raw, items_raw)

    # Attach fake .pk to each item (templates use item.pk)
    for item in items_raw:
        item.setdefault('pk', item.get('menu_item_id') or item.get('id'))

    ctx = {'categories': categories}
    return render(request, 'mingos/menu_list.html', ctx)


# ---------------------------------------------------------------------------
# Create order
# ---------------------------------------------------------------------------

def create_order(request):
    """GET /order/new/ — show form; POST /order/new/ — submit to order-service."""
    menu_base = SERVICES['menu']
    orders_base = SERVICES['orders']

    if request.method == 'POST':
        # Build order lines from form data: item_<id> = qty
        lines = []
        for key, val in request.POST.items():
            if key.startswith('item_'):
                try:
                    item_id = int(key.split('_', 1)[1])
                    qty = int(val)
                    if qty > 0:
                        lines.append({'menu_item_id': item_id, 'quantity': qty})
                except (ValueError, IndexError):
                    pass

        if not lines:
            error = "Please select at least one item with quantity > 0."
            # Re-render form with error
            categories_raw = _get(f"{menu_base}/api/categories/") or []
            items_raw = _get(f"{menu_base}/api/menu-items/") or []
            if isinstance(categories_raw, dict):
                categories_raw = categories_raw.get('results', [])
            if isinstance(items_raw, dict):
                items_raw = items_raw.get('results', [])
            for item in items_raw:
                item.setdefault('pk', item.get('menu_item_id') or item.get('id'))
            categories = _build_category_tree(categories_raw, items_raw)
            return render(request, 'mingos/create_order.html', {'categories': categories, 'error': error})

        payload = {
            'order_type': 'DINE_IN',
            'lines': lines,
        }
        result = _post(f"{orders_base}/api/orders/", json_data=payload)
        if result:
            return redirect('recent_orders')
        else:
            # Re-render with error
            categories_raw = _get(f"{menu_base}/api/categories/") or []
            items_raw = _get(f"{menu_base}/api/menu-items/") or []
            if isinstance(categories_raw, dict):
                categories_raw = categories_raw.get('results', [])
            if isinstance(items_raw, dict):
                items_raw = items_raw.get('results', [])
            for item in items_raw:
                item.setdefault('pk', item.get('menu_item_id') or item.get('id'))
            categories = _build_category_tree(categories_raw, items_raw)
            return render(request, 'mingos/create_order.html', {
                'categories': categories,
                'error': 'Failed to submit order. The order service may be down.',
            })

    # GET
    categories_raw = _get(f"{menu_base}/api/categories/") or []
    items_raw = _get(f"{menu_base}/api/menu-items/") or []
    if isinstance(categories_raw, dict):
        categories_raw = categories_raw.get('results', [])
    if isinstance(items_raw, dict):
        items_raw = items_raw.get('results', [])
    for item in items_raw:
        item.setdefault('pk', item.get('menu_item_id') or item.get('id'))
    categories = _build_category_tree(categories_raw, items_raw)
    return render(request, 'mingos/create_order.html', {'categories': categories})


# ---------------------------------------------------------------------------
# Recent orders
# ---------------------------------------------------------------------------

def recent_orders(request):
    """GET /orders/recent/"""
    orders_base = SERVICES['orders']

    orders_data = _get(f"{orders_base}/api/orders/") or []
    if isinstance(orders_data, dict):
        orders_data = orders_data.get('results', [])

    # Attach fake .items.all() so template iteration works unchanged
    for order in orders_data:
        raw_items = order.get('lines', order.get('items', []))
        # Normalise line items
        normalized = []
        for li in raw_items:
            normalized.append(type('LI', (), {
                'menu_item': type('MI', (), {'name': li.get('menu_item_name', li.get('name', '—'))})(),
                'quantity': li.get('quantity', 0),
                'unit_price': li.get('unit_price', 0),
                'line_amount': li.get('line_amount', li.get('line_total', 0)),
            })())
        order['items'] = type('QS', (), {'all': lambda self, _items=normalized: _items})()

        # Count helpers
        order.setdefault('item_count', len(raw_items))
        order.setdefault('total_qty', sum(li.get('quantity', 0) for li in raw_items))

    ctx = {'orders': orders_data}
    return render(request, 'mingos/recent_orders.html', ctx)


# ---------------------------------------------------------------------------
# Recipe view / edit
# ---------------------------------------------------------------------------

def recipe_view_edit(request, item_id):
    """GET/POST /menu/<id>/recipe/"""
    menu_base = SERVICES['menu']
    recipe_base = SERVICES['recipe']
    inv_base = SERVICES['inventory']

    # Fetch the menu item
    menu_item_data = _get(f"{menu_base}/api/menu-items/{item_id}/") or {}
    menu_item = type('MI', (), {
        'name': menu_item_data.get('name', f'Item {item_id}'),
        'pk': item_id,
    })()

    if request.method == 'POST':
        # Clear existing recipe then bulk-create
        _post(f"{recipe_base}/api/recipes/clear/", json_data={'menu_item_id': item_id})

        new_lines = []
        for key, val in request.POST.items():
            if key.startswith('ing_'):
                try:
                    ing_id = int(key.split('_', 1)[1])
                    qty = float(val)
                    if qty > 0:
                        new_lines.append({'menu_item_id': item_id, 'ingredient_id': ing_id, 'quantity_required': qty})
                except (ValueError, IndexError):
                    pass

        if new_lines:
            _post(f"{recipe_base}/api/recipes/", json_data=new_lines)

        return redirect('recipe_view_edit', item_id=item_id)

    # GET — load existing recipe and all ingredients
    recipes = _get(f"{recipe_base}/api/recipes/", params={'menu_item_id': item_id}) or []
    if isinstance(recipes, dict):
        recipes = recipes.get('results', [])

    # Map ingredient_id -> qty_required
    recipe_map = {}
    for row in recipes:
        ing_id = row.get('ingredient_id') or row.get('ingredient')
        recipe_map[ing_id] = row.get('quantity_required', 0)

    all_ingredients = _get(f"{inv_base}/api/ingredients/") or []
    if isinstance(all_ingredients, dict):
        all_ingredients = all_ingredients.get('results', [])

    # Augment ingredient dicts with current_qty and pk
    ingredients = []
    for ing in all_ingredients:
        ing_id = ing.get('ingredient_id') or ing.get('id')
        ingredients.append(type('Ing', (), {
            'pk': ing_id,
            'name': ing.get('name', ''),
            'unit_of_measure': ing.get('unit_of_measure', ''),
            'current_qty': recipe_map.get(ing_id, 0),
        })())

    ctx = {
        'menu_item': menu_item,
        'ingredients': ingredients,
    }
    return render(request, 'mingos/recipe_view_edit.html', ctx)


# ---------------------------------------------------------------------------
# Recipe detail (read-only)
# ---------------------------------------------------------------------------

def recipe_detail(request, item_id):
    """GET /menu/<id>/recipe/view/"""
    menu_base = SERVICES['menu']
    recipe_base = SERVICES['recipe']
    inv_base = SERVICES['inventory']

    menu_item_data = _get(f"{menu_base}/api/menu-items/{item_id}/") or {}
    menu_item = type('MI', (), {
        'name': menu_item_data.get('name', f'Item {item_id}'),
        'pk': item_id,
    })()

    recipes = _get(f"{recipe_base}/api/recipes/", params={'menu_item_id': item_id}) or []
    if isinstance(recipes, dict):
        recipes = recipes.get('results', [])

    all_ingredients = _get(f"{inv_base}/api/ingredients/") or []
    if isinstance(all_ingredients, dict):
        all_ingredients = all_ingredients.get('results', [])

    ing_map = {}
    for ing in all_ingredients:
        ing_id = ing.get('ingredient_id') or ing.get('id')
        ing_map[ing_id] = ing

    recipe_rows = []
    for row in recipes:
        ing_id = row.get('ingredient_id') or row.get('ingredient')
        ing_data = ing_map.get(ing_id, {})
        recipe_rows.append(type('RR', (), {
            'ingredient': type('Ing', (), {
                'name': ing_data.get('name', f'Ingredient {ing_id}'),
                'unit_of_measure': ing_data.get('unit_of_measure', ''),
            })(),
            'quantity_required': row.get('quantity_required', 0),
        })())

    ctx = {
        'menu_item': menu_item,
        'recipe_rows': recipe_rows,
    }
    return render(request, 'mingos/recipe_detail.html', ctx)
