"""
ArtMarket - Vues Commandes & Panier

La logique la plus importante est dans checkout() :
- Vérification de disponibilité de chaque œuvre
- Calcul des commissions
- Marquage comme vendu (atomique avec @transaction.atomic)
"""
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.conf import settings

from .models import Order, OrderItem, CartItem
from .serializers import (
    OrderSerializer, CreateOrderSerializer,
    CartItemSerializer, AddToCartSerializer,
)
from products.models import Artwork
from accounts.permissions import IsAdminUser


# =============================================
# PANIER
# =============================================

class CartView(generics.ListAPIView):
    """
    GET /api/orders/cart/
    Voir son panier
    """
    serializer_class   = CartItemSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Nettoyer les réservations expirées avant d'afficher
        self._cleanup_expired_reservations()
        return CartItem.objects.filter(
            user=self.request.user
        ).select_related('artwork__artist', 'artwork__category')

    def _cleanup_expired_reservations(self):
        """Libère les œuvres dont la réservation a expiré."""
        from django.utils import timezone
        cart_items = CartItem.objects.filter(
            user=self.request.user
        ).select_related('artwork')

        for item in cart_items:
            artwork = item.artwork
            # Vérifier si la réservation a expiré
            if (artwork.status == 'reserved' and
                artwork.reserved_by == self.request.user and
                artwork.reserved_until and
                timezone.now() > artwork.reserved_until):
                artwork.release()
                item.delete()


class AddToCartView(APIView):
    """
    POST /api/orders/cart/add/
    Ajouter une œuvre au panier (avec réservation temporaire)
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = AddToCartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        artwork_id = serializer.validated_data['artwork_id']

        try:
            artwork = Artwork.objects.get(pk=artwork_id)
        except Artwork.DoesNotExist:
            return Response({'error': 'Œuvre introuvable.'}, status=404)

        # Vérifier si déjà dans le panier
        if CartItem.objects.filter(user=request.user, artwork=artwork).exists():
            return Response({'error': 'Cette œuvre est déjà dans votre panier.'}, status=400)

        # Tenter de réserver l'œuvre (15 minutes)
        # On utilise select_for_update() pour éviter les conditions de course
        with transaction.atomic():
            artwork = Artwork.objects.select_for_update().get(pk=artwork_id)
            if not artwork.is_available():
                return Response(
                    {'error': 'Cette œuvre n\'est plus disponible.'},
                    status=status.HTTP_409_CONFLICT
                )
            artwork.reserve(request.user)
            CartItem.objects.create(user=request.user, artwork=artwork)

        return Response({
            'message': f'"{artwork.title}" ajouté au panier. Réservée 15 minutes.',
            'reserved_until': artwork.reserved_until,
        }, status=201)


class RemoveFromCartView(APIView):
    """
    DELETE /api/orders/cart/<artwork_id>/remove/
    Retirer une œuvre du panier (libère la réservation)
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request, artwork_id):
        try:
            cart_item = CartItem.objects.get(user=request.user, artwork_id=artwork_id)
        except CartItem.DoesNotExist:
            return Response({'error': 'Article introuvable dans le panier.'}, status=404)

        # Libérer la réservation
        cart_item.artwork.release()
        cart_item.delete()

        return Response({'message': 'Article retiré du panier.'})


# =============================================
# CHECKOUT (PAIEMENT)
# =============================================

class CheckoutView(APIView):
    """
    POST /api/orders/checkout/

    C'est la vue la plus critique :
    1. Vérifier que toutes les œuvres du panier sont disponibles
    2. Calculer les totaux et commissions
    3. Créer la commande et les items (atomique)
    4. Marquer chaque œuvre comme vendue
    5. Vider le panier
    """
    permission_classes = [IsAuthenticated]

    @transaction.atomic  # Tout ou rien : si une erreur survient, tout est annulé
    def post(self, request):
        serializer = CreateOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        cart_items = CartItem.objects.filter(user=user).select_related('artwork')

        if not cart_items.exists():
            return Response({'error': 'Votre panier est vide.'}, status=400)

        # ---- Étape 1 : Vérifier la disponibilité de toutes les œuvres ----
        commission_rate = getattr(settings, 'PLATFORM_COMMISSION_RATE', 0.10)
        subtotal = 0
        total_commission = 0
        items_to_create = []

        for cart_item in cart_items:
            # Verrouillage optimiste pour éviter les achats simultanés
            artwork = Artwork.objects.select_for_update().get(pk=cart_item.artwork.pk)

            # Vérifier que l'œuvre est encore disponible (ou réservée par cet user)
            if artwork.status == 'sold':
                return Response(
                    {'error': f'"{artwork.title}" a déjà été vendue.'},
                    status=status.HTTP_409_CONFLICT
                )
            if artwork.status == 'reserved' and artwork.reserved_by != user:
                return Response(
                    {'error': f'"{artwork.title}" est réservée par un autre acheteur.'},
                    status=status.HTTP_409_CONFLICT
                )

            price       = float(artwork.price)
            commission  = round(price * commission_rate, 2)
            net_earning = round(price - commission, 2)

            subtotal         += price
            total_commission += commission

            items_to_create.append({
                'artwork':           artwork,
                'price_at_purchase': price,
                'commission_amount': commission,
                'artist_earnings':   net_earning,
            })

        # ---- Étape 2 : Créer la commande ----
        tva_rate     = 0.20  # 20% TVA
        total_w_tax  = round(subtotal * (1 + tva_rate), 2)

        order = Order.objects.create(
            buyer            = user,
            payment_method   = serializer.validated_data['payment_method'],
            subtotal         = subtotal,
            total_commission = total_commission,
            total_with_tax   = total_w_tax,
            shipping_address = serializer.validated_data.get('shipping_address', ''),
            shipping_city    = serializer.validated_data.get('shipping_city', ''),
            shipping_country = serializer.validated_data.get('shipping_country', 'Côte d\'Ivoire'),
        )

        # ---- Étape 3 : Créer les items et marquer les œuvres comme vendues ----
        for item_data in items_to_create:
            OrderItem.objects.create(order=order, **item_data)
            item_data['artwork'].mark_as_sold()

        # ---- Étape 4 : Vider le panier ----
        cart_items.delete()

        return Response({
            'message':      'Commande confirmée avec succès !',
            'order_number': order.order_number,
            'total':        order.total_with_tax,
            'order':        OrderSerializer(order).data,
        }, status=201)


# =============================================
# HISTORIQUE DES COMMANDES
# =============================================

class MyOrdersView(generics.ListAPIView):
    """
    GET /api/orders/
    Historique des commandes de l'utilisateur connecté
    """
    serializer_class   = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(
            buyer=self.request.user
        ).prefetch_related('items__artwork__artist').order_by('-created_at')


class OrderDetailView(generics.RetrieveAPIView):
    """
    GET /api/orders/<order_number>/
    Détail d'une commande
    """
    serializer_class   = OrderSerializer
    permission_classes = [IsAuthenticated]
    lookup_field       = 'order_number'

    def get_queryset(self):
        return Order.objects.filter(buyer=self.request.user)


# =============================================
# VUES ARTISTE : ses ventes
# =============================================

class ArtistSalesView(generics.ListAPIView):
    """
    GET /api/orders/my-sales/
    L'artiste voit ses ventes (les commandes contenant ses œuvres)
    """
    permission_classes = [IsAuthenticated]

    def list(self, request, *args, **kwargs):
        # Trouver tous les items de commande pour les œuvres de cet artiste
        from orders.serializers import OrderItemSerializer
        items = OrderItem.objects.filter(
            artwork__artist=request.user
        ).select_related('order', 'artwork', 'order__buyer').order_by('-order__created_at')

        data = []
        for item in items:
            data.append({
                'order_number':     item.order.order_number,
                'buyer_name':       item.order.buyer.get_full_name(),
                'artwork_title':    item.artwork.title,
                'price':            item.price_at_purchase,
                'commission':       item.commission_amount,
                'net_earnings':     item.artist_earnings,
                'order_status':     item.order.status,
                'date':             item.order.created_at,
            })

        return Response(data)


# =============================================
# VUES ADMIN
# =============================================

class AdminOrderListView(generics.ListAPIView):
    """
    GET /api/orders/admin/all/
    Admin : voir toutes les commandes
    """
    serializer_class   = OrderSerializer
    permission_classes = [IsAdminUser]
    queryset           = Order.objects.all().prefetch_related('items').order_by('-created_at')


class AdminUpdateOrderStatusView(APIView):
    """
    PATCH /api/orders/admin/<order_number>/status/
    Admin : mettre à jour le statut de livraison
    """
    permission_classes = [IsAdminUser]

    def patch(self, request, order_number):
        try:
            order = Order.objects.get(order_number=order_number)
        except Order.DoesNotExist:
            return Response({'error': 'Commande introuvable.'}, status=404)

        new_status = request.data.get('status')
        if new_status not in dict(Order.STATUS_CHOICES):
            return Response({'error': 'Statut invalide.'}, status=400)

        order.status = new_status

        # Enregistrer les dates de livraison
        from django.utils import timezone
        if new_status == Order.STATUS_SHIPPED:
            order.shipped_at = timezone.now()
            tracking = request.data.get('tracking_number', '')
            if tracking:
                order.tracking_number = tracking
        elif new_status == Order.STATUS_DELIVERED:
            order.delivered_at = timezone.now()

        order.save()
        return Response({'message': f'Statut mis à jour : {new_status}', 'order': OrderSerializer(order).data})
