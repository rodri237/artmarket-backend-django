"""
ArtMarket - Serializers Commandes
"""
from rest_framework import serializers
from .models import Order, OrderItem, CartItem
from products.serializers import ArtworkListSerializer


class OrderItemSerializer(serializers.ModelSerializer):
    artwork_title  = serializers.CharField(source='artwork.title',        read_only=True)
    artwork_image  = serializers.CharField(source='artwork.image_display', read_only=True)
    artist_name    = serializers.CharField(source='artwork.artist.get_full_name', read_only=True)

    class Meta:
        model  = OrderItem
        fields = ['id', 'artwork', 'artwork_title', 'artwork_image',
                  'artist_name', 'price_at_purchase', 'commission_amount', 'artist_earnings']


class OrderSerializer(serializers.ModelSerializer):
    items      = OrderItemSerializer(many=True, read_only=True)
    buyer_name = serializers.CharField(source='buyer.get_full_name', read_only=True)
    buyer_email= serializers.CharField(source='buyer.email', read_only=True)

    class Meta:
        model  = Order
        fields = [
            'id', 'order_number', 'buyer_name', 'buyer_email',
            'status', 'payment_method', 'subtotal',
            'total_commission', 'total_with_tax',
            'shipping_address', 'shipping_city', 'shipping_country',
            'tracking_number', 'shipped_at', 'delivered_at',
            'items', 'created_at',
        ]
        read_only_fields = ['order_number', 'subtotal', 'total_commission', 'total_with_tax']


class CreateOrderSerializer(serializers.Serializer):
    """
    Serializer pour créer une commande depuis le panier.
    """
    payment_method   = serializers.ChoiceField(choices=Order.PAYMENT_CHOICES)
    shipping_address = serializers.CharField(required=False, allow_blank=True)
    shipping_city    = serializers.CharField(required=False, allow_blank=True)
    shipping_country = serializers.CharField(required=False, default='Côte d\'Ivoire')


class CartItemSerializer(serializers.ModelSerializer):
    artwork = ArtworkListSerializer(read_only=True)

    class Meta:
        model  = CartItem
        fields = ['id', 'artwork', 'added_at']


class AddToCartSerializer(serializers.Serializer):
    artwork_id = serializers.IntegerField()
