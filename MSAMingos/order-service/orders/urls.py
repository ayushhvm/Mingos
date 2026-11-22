from django.urls import path
from . import views

urlpatterns = [
    path('orders/stats/', views.order_stats),
    path('orders/daily-sales/', views.order_daily_sales),
    path('orders/top-items/', views.order_top_items),
    path('orders/category-revenue/', views.order_category_revenue),
    path('orders/category-sales/', views.order_category_revenue),
    path('orders/', views.order_list_create),
    path('orders/<int:pk>/', views.order_detail),
    path('orders/<int:pk>/status/', views.order_status_update),
]
