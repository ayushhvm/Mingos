from decimal import Decimal

from rest_framework import serializers

from .clients import fetch_menu_item
from .models import CustomerOrder, OrderItem

ORDER_TYPE_ALIASES = {
    'DINE_IN': 'DINE_IN',
    'DINE-IN': 'DINE_IN',
    'DINE IN': 'DINE_IN',
    'TAKEAWAY': 'TAKEAWAY',
    'TAKE AWAY': 'TAKEAWAY',
    'TAKE-AWAY': 'TAKEAWAY',
    'ONLINE': 'ONLINE',
}


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = [
            'id', 'menu_item_id', 'menu_item_name', 'category_name',
            'quantity', 'unit_price', 'line_amount',
        ]
        read_only_fields = ['line_amount']


class OrderItemCreateSerializer(serializers.Serializer):
    menu_item_id = serializers.IntegerField()
    quantity = serializers.IntegerField(min_value=1)
    menu_item_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    category_name = serializers.CharField(max_length=100, required=False, allow_blank=True)
    unit_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False)


class CustomerOrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    lines = OrderItemSerializer(source='items', many=True, read_only=True)

    class Meta:
        model = CustomerOrder
        fields = [
            'order_id', 'order_datetime', 'order_type', 'order_status',
            'payment_mode', 'total_amount', 'items', 'lines',
        ]
        read_only_fields = ['order_id', 'order_datetime', 'total_amount']


class CustomerOrderCreateSerializer(serializers.Serializer):
    order_type = serializers.CharField(required=False, default='DINE_IN')
    payment_mode = serializers.CharField(max_length=50, required=False, allow_null=True, allow_blank=True)
    items = OrderItemCreateSerializer(many=True)

    def validate_order_type(self, value):
        key = (value or 'DINE_IN').strip().upper().replace('_', ' ')
        # also accept already-normalized values
        normalized = ORDER_TYPE_ALIASES.get(key.replace(' ', '_'), None)
        if normalized is None:
            normalized = ORDER_TYPE_ALIASES.get(key, None)
        if normalized is None:
            compact = (value or '').strip().upper().replace('-', '_').replace(' ', '_')
            normalized = ORDER_TYPE_ALIASES.get(compact)
        if normalized is None:
            raise serializers.ValidationError("order_type must be DINE_IN, TAKEAWAY, or ONLINE.")
        return normalized

    def validate(self, attrs):
        raw_items = attrs.get('items') or []
        if not raw_items:
            raise serializers.ValidationError("At least one item is required.")

        enriched = []
        for line in raw_items:
            name = (line.get('menu_item_name') or '').strip()
            price = line.get('unit_price')
            category = (line.get('category_name') or '').strip()
            if not name or price is None or not category:
                try:
                    menu_item = fetch_menu_item(line['menu_item_id'])
                except Exception as exc:
                    raise serializers.ValidationError(
                        f"Could not load menu item {line['menu_item_id']} from menu-service: {exc}"
                    )
                name = name or menu_item.get('name') or f"Item {line['menu_item_id']}"
                if price is None:
                    price = Decimal(str(menu_item.get('price') or 0))
                category = category or menu_item.get('category_name') or 'Uncategorized'
                if menu_item.get('is_available') is False:
                    raise serializers.ValidationError(f"{name} is not available.")
            enriched.append({
                'menu_item_id': line['menu_item_id'],
                'menu_item_name': name,
                'category_name': category,
                'quantity': line['quantity'],
                'unit_price': Decimal(str(price)),
            })
        attrs['items'] = enriched
        return attrs

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        total = Decimal('0')
        for item in items_data:
            item['line_amount'] = item['quantity'] * item['unit_price']
            total += item['line_amount']

        order = CustomerOrder.objects.create(total_amount=total, **validated_data)
        for item in items_data:
            OrderItem.objects.create(customer_order=order, **item)
        return order


class OrderStatusUpdateSerializer(serializers.Serializer):
    order_status = serializers.ChoiceField(choices=['PENDING', 'PREPARING', 'SERVED', 'CANCELLED'])
