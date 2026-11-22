from django.urls import path
from .views import MenuCategoryListView, MenuItemListCreateView, MenuItemDetailView

urlpatterns = [
    path('categories/', MenuCategoryListView.as_view(), name='category-list'),
    path('menu-items/', MenuItemListCreateView.as_view(), name='menuitem-list-create'),
    path('menu-items/<int:menu_item_id>/', MenuItemDetailView.as_view(), name='menuitem-detail'),
]
