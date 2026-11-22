from django.db import models


class MenuCategory(models.Model):
    category_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=200, blank=True, null=True)

    class Meta:
        db_table = 'menu_category'

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    menu_item_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    is_available = models.BooleanField(default=True)
    spice_level = models.CharField(max_length=20, blank=True, null=True)
    is_vegetarian = models.BooleanField(default=False)
    category = models.ForeignKey(
        MenuCategory,
        on_delete=models.SET_NULL,
        null=True,
        related_name='items'
    )

    class Meta:
        db_table = 'menu_item'

    def __str__(self):
        return self.name
