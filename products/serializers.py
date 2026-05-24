"""
ArtMarket - Serializers Produits
"""
from rest_framework import serializers
from .models import Artwork, Category, ArtworkLike, Favorite
from accounts.serializers import UserPublicSerializer


class CategorySerializer(serializers.ModelSerializer):
    artwork_count = serializers.SerializerMethodField()

    class Meta:
        model  = Category
        fields = ['id', 'name', 'slug', 'description', 'image', 'artwork_count']

    def get_artwork_count(self, obj):
        return obj.artworks.filter(status='available').count()


class ArtworkListSerializer(serializers.ModelSerializer):
    """
    Serializer léger pour la liste du catalogue.
    On n'inclut pas tous les détails pour optimiser les performances.
    """
    artist_name   = serializers.CharField(source='artist.get_full_name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    image_display = serializers.ReadOnlyField()
    is_liked      = serializers.SerializerMethodField()
    is_favorited  = serializers.SerializerMethodField()
    commission    = serializers.ReadOnlyField(source='commission_amount')
    net_earnings  = serializers.ReadOnlyField(source='artist_earnings')

    class Meta:
        model  = Artwork
        fields = [
            'id', 'title', 'artist_name', 'category_name',
            'description', 'price', 'commission', 'net_earnings',
            'image_display', 'status', 'artwork_type',
            'likes_count', 'is_liked', 'is_favorited',
            'creation_date', 'exposition_date', 'created_at',
        ]

    def get_is_liked(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return ArtworkLike.objects.filter(user=request.user, artwork=obj).exists()
        return False

    def get_is_favorited(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return Favorite.objects.filter(user=request.user, artwork=obj).exists()
        return False


class ArtworkDetailSerializer(ArtworkListSerializer):
    """
    Serializer complet pour la fiche produit.
    Inclut les infos de l'artiste et l'idée originale.
    """
    artist = UserPublicSerializer(read_only=True)

    class Meta(ArtworkListSerializer.Meta):
        fields = ArtworkListSerializer.Meta.fields + [
            'original_idea', 'artist', 'digital_file',
            'reserved_until', 'views_count',
        ]


class ArtworkCreateSerializer(serializers.ModelSerializer):
    """
    Serializer pour la création d'une œuvre par un artiste.
    """
    class Meta:
        model  = Artwork
        fields = [
            'title', 'category', 'description', 'original_idea',
            'price', 'creation_date', 'exposition_date',
            'artwork_type', 'image', 'image_url', 'digital_file',
        ]

    def validate_price(self, value):
        if value <= 0:
            raise serializers.ValidationError("Le prix doit être supérieur à 0.")
        return value

    def create(self, validated_data):
        # L'artiste est automatiquement l'utilisateur connecté
        validated_data['artist'] = self.context['request'].user
        return super().create(validated_data)


class FavoriteSerializer(serializers.ModelSerializer):
    artwork = ArtworkListSerializer(read_only=True)

    class Meta:
        model  = Favorite
        fields = ['id', 'artwork', 'created_at']
