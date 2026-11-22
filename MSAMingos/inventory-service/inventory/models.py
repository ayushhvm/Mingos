from django.db import models


class Supplier(models.Model):
    supplier_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(max_length=100, blank=True, null=True)
    address = models.CharField(max_length=200, blank=True, null=True)
    gst_number = models.CharField(max_length=20, blank=True, null=True)
    status = models.CharField(max_length=20, blank=True, null=True)

    class Meta:
        db_table = 'supplier'

    def __str__(self):
        return self.name


class Ingredient(models.Model):
    ingredient_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    unit_of_measure = models.CharField(max_length=20)
    current_stock_qty = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    safety_stock_qty = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    reorder_level = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_perishable = models.BooleanField(default=False)
    status = models.CharField(max_length=20, blank=True, null=True)

    class Meta:
        db_table = 'ingredient'

    def __str__(self):
        return self.name


class SupplierIngredient(models.Model):
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE)
    ingredient = models.ForeignKey(Ingredient, on_delete=models.CASCADE)

    class Meta:
        db_table = 'supplier_ingredient'
        unique_together = ('supplier', 'ingredient')

    def __str__(self):
        return f"{self.supplier} - {self.ingredient}"


class PurchaseOrder(models.Model):
    po_id = models.AutoField(primary_key=True)
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.PROTECT,
        related_name='purchase_orders'
    )
    order_date = models.DateField()
    received_date = models.DateField(blank=True, null=True)
    expected_delivery_date = models.DateField(blank=True, null=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=20, blank=True, null=True)

    class Meta:
        db_table = 'purchase_order'

    def __str__(self):
        return f"PO-{self.po_id}"


class PurchaseOrderLine(models.Model):
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name='lines'
    )
    line_no = models.IntegerField()
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT)
    ordered_qty = models.DecimalField(max_digits=10, decimal_places=2)
    received_qty = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = 'purchase_order_line'
        unique_together = ('purchase_order', 'line_no')

    def __str__(self):
        return f"PO-{self.purchase_order_id} Line {self.line_no}"
