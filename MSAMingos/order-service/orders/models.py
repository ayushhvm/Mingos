from django.db import models


class CustomerOrder(models.Model):
    ORDER_TYPE_CHOICES = [
        ('DINE_IN', 'Dine In'),
        ('TAKEAWAY', 'Takeaway'),
        ('ONLINE', 'Online'),
    ]
    ORDER_STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PREPARING', 'Preparing'),
        ('SERVED', 'Served'),
        ('CANCELLED', 'Cancelled'),
    ]

    order_id = models.AutoField(primary_key=True)
    order_datetime = models.DateTimeField(auto_now_add=True)
    order_type = models.CharField(
        max_length=20,
        choices=ORDER_TYPE_CHOICES,
        default='DINE_IN',
    )
    order_status = models.CharField(
        max_length=20,
        choices=ORDER_STATUS_CHOICES,
        default='PENDING',
    )
    payment_mode = models.CharField(max_length=50, blank=True, null=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ['-order_datetime']

    def __str__(self):
        return f"Order #{self.order_id} [{self.order_status}]"


class OrderItem(models.Model):
    customer_order = models.ForeignKey(
        CustomerOrder,
        on_delete=models.CASCADE,
        related_name='items',
    )
    menu_item_id = models.IntegerField()
    menu_item_name = models.CharField(max_length=100)
    category_name = models.CharField(max_length=100, blank=True, default='')
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = ('customer_order', 'menu_item_id')

    def __str__(self):
        return f"{self.menu_item_name} x{self.quantity} (Order #{self.customer_order_id})"
