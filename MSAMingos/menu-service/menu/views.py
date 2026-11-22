from rest_framework import generics, filters
from .models import MenuCategory, MenuItem
from .serializers import MenuCategorySerializer, MenuItemSerializer


class MenuCategoryListView(generics.ListAPIView):
    queryset = MenuCategory.objects.all()
    serializer_class = MenuCategorySerializer


class MenuItemListCreateView(generics.ListCreateAPIView):
    serializer_class = MenuItemSerializer

    def get_queryset(self):
        queryset = MenuItem.objects.select_related('category').all()
        category_id = self.request.query_params.get('category')
        if category_id is not None:
            queryset = queryset.filter(category__category_id=category_id)
        return queryset


class MenuItemDetailView(generics.RetrieveUpdateAPIView):
    queryset = MenuItem.objects.select_related('category').all()
    serializer_class = MenuItemSerializer
    lookup_field = 'menu_item_id'
    http_method_names = ['get', 'patch', 'head', 'options']
