from django.urls import path
from . import views

urlpatterns = [
    path('ingredients/', views.IngredientListView.as_view(), name='ingredient-list'),
    path('ingredients/low-stock/', views.IngredientLowStockView.as_view(), name='ingredient-low-stock'),
    path('ingredients/consume/', views.consume_stock, name='ingredient-consume'),
    path('ingredients/<int:pk>/', views.IngredientDetailView.as_view(), name='ingredient-detail'),
    path('suppliers/', views.SupplierListView.as_view(), name='supplier-list'),
    path('purchase-orders/', views.PurchaseOrderListCreateView.as_view(), name='purchase-order-list-create'),
]
