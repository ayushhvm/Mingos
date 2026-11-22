from django.db import models


class Recipe(models.Model):
    menu_item_id = models.IntegerField()
    ingredient_id = models.IntegerField()
    ingredient_name = models.CharField(max_length=100)
    unit_of_measure = models.CharField(max_length=20)
    quantity_required = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        unique_together = ('menu_item_id', 'ingredient_id')

    def __str__(self):
        return f"Recipe: menu_item={self.menu_item_id}, ingredient={self.ingredient_name}"
