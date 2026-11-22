from django.urls import path
from . import views

urlpatterns = [
    path('analytics/dashboard/', views.DashboardView.as_view(), name='analytics-dashboard'),
    path('analytics/sales/', views.SalesView.as_view(), name='analytics-sales'),
    path('analytics/inventory/', views.InventoryView.as_view(), name='analytics-inventory'),
]
