from django.urls import path
from .views import RecipeListCreateView, RecipeDetailView, RecipeClearView

urlpatterns = [
    path('recipes/', RecipeListCreateView.as_view(), name='recipe-list-create'),
    path('recipes/clear/', RecipeClearView.as_view(), name='recipe-clear'),
    path('recipes/<int:pk>/', RecipeDetailView.as_view(), name='recipe-detail'),
]
