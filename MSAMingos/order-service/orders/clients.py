"""REST calls from order-service to menu, recipe, and inventory."""
import logging
from decimal import Decimal

import requests
from django.conf import settings

logger = logging.getLogger(__name__)
TIMEOUT = 5


class ServiceUnavailable(Exception):
    """Raised when a downstream microservice cannot be reached or errors."""


class InsufficientStock(ServiceUnavailable):
    """Raised when inventory-service rejects a stock deduction."""


def _get(url, params=None):
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as exc:
        logger.warning("Downstream GET failed: %s params=%s — %s", url, params, exc)
        raise ServiceUnavailable(str(exc)) from exc


def _post(url, payload):
    try:
        response = requests.post(url, json=payload, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as exc:
        logger.warning("Downstream POST failed: %s payload=%s — %s", url, payload, exc)
        raise ServiceUnavailable(str(exc)) from exc


def fetch_menu_item(menu_item_id):
    base = settings.SERVICE_URLS['menu']
    return _get(f"{base}/api/menu-items/{menu_item_id}/")


def fetch_recipe(menu_item_id):
    base = settings.SERVICE_URLS['recipe']
    data = _get(f"{base}/api/recipes/", params={'menu_item_id': menu_item_id})
    if isinstance(data, dict):
        return data.get('results', [])
    return data or []


def consume_stock(lines):
    """Ask inventory-service to subtract ingredient quantities.

    Raises InsufficientStock when inventory reports not enough stock, and
    ServiceUnavailable when inventory-service is unreachable. Callers must
    handle both so an order is never committed without a successful deduction.
    """
    if not lines:
        return []
    base = settings.SERVICE_URLS['inventory']
    try:
        response = requests.post(
            f"{base}/api/ingredients/consume/",
            json={'lines': lines},
            timeout=TIMEOUT,
        )
    except requests.exceptions.RequestException as exc:
        logger.warning("Inventory service unreachable: %s", exc)
        raise ServiceUnavailable("inventory service is unavailable") from exc

    if response.status_code == 400:
        try:
            detail = response.json().get('detail', 'stock deduction rejected')
        except ValueError:
            detail = 'stock deduction rejected'
        logger.warning("Inventory rejected stock deduction: %s", detail)
        raise InsufficientStock(detail)

    try:
        response.raise_for_status()
    except requests.exceptions.RequestException as exc:
        logger.warning("Inventory consume failed: %s", exc)
        raise ServiceUnavailable(str(exc)) from exc

    return response.json().get('updated', [])


def recipe_usage_for_items(items):
    """Expand order line items into ingredient quantities using the recipe service.

    `items` is an iterable of dicts with `menu_item_id` and `quantity`.
    Recipe-service failures are logged and skipped (best-effort); the caller
    decides how to treat an empty usage list.
    """
    usage = {}
    for item in items:
        menu_item_id = item.get('menu_item_id')
        quantity = int(item.get('quantity') or 1)
        try:
            rows = fetch_recipe(menu_item_id)
        except ServiceUnavailable as exc:
            logger.warning("Recipe lookup failed for menu item %s: %s", menu_item_id, exc)
            continue
        for row in rows:
            ingredient_id = row.get('ingredient_id')
            if ingredient_id is None:
                continue
            qty = Decimal(str(row.get('quantity_required') or 0)) * quantity
            usage[ingredient_id] = usage.get(ingredient_id, Decimal('0')) + qty
    return [
        {'ingredient_id': ingredient_id, 'quantity': str(qty)}
        for ingredient_id, qty in usage.items()
        if qty > 0
    ]


def recipe_usage_for_order(order):
    """Expand an order into ingredient quantities using the recipe service."""
    return recipe_usage_for_items(
        {'menu_item_id': i.menu_item_id, 'quantity': i.quantity} for i in order.items.all()
    )
