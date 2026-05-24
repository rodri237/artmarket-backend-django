"""
ArtMarket - URLs Commandes
Préfixe : /api/orders/
"""
from django.urls import path
from .views import (
    CartView, AddToCartView, RemoveFromCartView,
    CheckoutView, MyOrdersView, OrderDetailView,
    ArtistSalesView, AdminOrderListView, AdminUpdateOrderStatusView,
)

urlpatterns = [
    # Panier
    path('cart/',                          CartView.as_view(),              name='cart'),
    path('cart/add/',                      AddToCartView.as_view(),         name='cart-add'),
    path('cart/<int:artwork_id>/remove/',  RemoveFromCartView.as_view(),    name='cart-remove'),

    # Paiement
    path('checkout/',                      CheckoutView.as_view(),          name='checkout'),

    # Historique
    path('',                               MyOrdersView.as_view(),          name='my-orders'),
    path('<str:order_number>/',            OrderDetailView.as_view(),       name='order-detail'),

    # Artiste : ses ventes
    path('my-sales/',                      ArtistSalesView.as_view(),       name='artist-sales'),

    # Admin
    path('admin/all/',                                AdminOrderListView.as_view(),       name='admin-orders'),
    path('admin/<str:order_number>/status/',          AdminUpdateOrderStatusView.as_view(), name='admin-order-status'),
]
