"""
ArtMarket - URLs Produits
Préfixe : /api/products/
"""
from django.urls import path
from .views import (
    CategoryListView,
    ArtworkListView, ArtworkDetailView,
    MyArtworksView, ArtworkUpdateDeleteView,
    ToggleLikeView, ToggleFavoriteView, FavoriteListView,
    AdminArtworkListView, AdminDeleteArtworkView,
)

urlpatterns = [
    # Catégories
    path('categories/', CategoryListView.as_view(), name='category-list'),

    # Catalogue public
    path('',         ArtworkListView.as_view(),  name='artwork-list'),
    path('<int:pk>/', ArtworkDetailView.as_view(), name='artwork-detail'),

    # Artiste : gestion de ses œuvres
    path('my-artworks/',           MyArtworksView.as_view(),          name='my-artworks'),
    path('<int:pk>/manage/',       ArtworkUpdateDeleteView.as_view(),  name='artwork-manage'),

    # Likes & Favoris
    path('<int:pk>/like/',         ToggleLikeView.as_view(),           name='artwork-like'),
    path('<int:pk>/favorite/',     ToggleFavoriteView.as_view(),       name='artwork-favorite'),
    path('favorites/',             FavoriteListView.as_view(),         name='favorites'),

    # Admin
    path('admin/all/',             AdminArtworkListView.as_view(),     name='admin-artworks'),
    path('admin/<int:pk>/delete/', AdminDeleteArtworkView.as_view(),   name='admin-delete-artwork'),
]
