"""
ArtMarket - Vues Produits (Œuvres)
"""
from rest_framework import generics, status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db import transaction
from django.db.models import Q

from .models import Artwork, Category, ArtworkLike, Favorite
from .serializers import (
    ArtworkListSerializer, ArtworkDetailSerializer,
    ArtworkCreateSerializer, CategorySerializer, FavoriteSerializer,
)
from accounts.permissions import IsArtist, IsOwnerOrAdmin, IsAdminUser


# =============================================
# CATÉGORIES
# =============================================

class CategoryListView(generics.ListCreateAPIView):
    """
    GET  /api/products/categories/  → Liste des catégories
    POST /api/products/categories/  → Créer (admin seulement)
    """
    queryset           = Category.objects.all()
    serializer_class   = CategorySerializer
    permission_classes = [AllowAny]

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [AllowAny()]


# =============================================
# CATALOGUE (LISTE + DÉTAIL)
# =============================================

class ArtworkListView(generics.ListAPIView):
    """
    GET /api/products/
    Catalogue public avec recherche et filtres.

    Paramètres URL :
    - search    : recherche texte (titre, artiste, description)
    - category  : slug de catégorie
    - price_min : prix minimum
    - price_max : prix maximum
    - status    : available | reserved | sold
    - type      : physical | digital
    - ordering  : price | -price | created_at | -created_at | likes_count
    """
    serializer_class   = ArtworkListSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        queryset = Artwork.objects.select_related('artist', 'category')

        # Recherche textuelle
        search = self.request.query_params.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(artist__first_name__icontains=search) |
                Q(artist__last_name__icontains=search)
            )

        # Filtre catégorie
        category = self.request.query_params.get('category', '')
        if category:
            queryset = queryset.filter(category__slug=category)

        # Filtre prix
        price_min = self.request.query_params.get('price_min', '')
        price_max = self.request.query_params.get('price_max', '')
        if price_min:
            queryset = queryset.filter(price__gte=price_min)
        if price_max:
            queryset = queryset.filter(price__lte=price_max)

        # Filtre statut (par défaut : disponibles seulement)
        art_status = self.request.query_params.get('status', 'available')
        if art_status != 'all':
            queryset = queryset.filter(status=art_status)

        # Filtre type
        art_type = self.request.query_params.get('type', '')
        if art_type:
            queryset = queryset.filter(artwork_type=art_type)

        # Tri
        ordering = self.request.query_params.get('ordering', '-created_at')
        allowed_orderings = ['price', '-price', 'created_at', '-created_at', 'likes_count', '-likes_count']
        if ordering in allowed_orderings:
            queryset = queryset.order_by(ordering)

        return queryset


class ArtworkDetailView(generics.RetrieveAPIView):
    """
    GET /api/products/<id>/
    Fiche produit complète (incrément du compteur de vues)
    """
    serializer_class   = ArtworkDetailSerializer
    permission_classes = [AllowAny]
    queryset           = Artwork.objects.select_related('artist', 'category')

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        # Incrémenter les vues
        Artwork.objects.filter(pk=instance.pk).update(views_count=instance.views_count + 1)
        serializer = self.get_serializer(instance)
        return Response(serializer.data)


# =============================================
# GESTION ARTISTE (CRUD ses œuvres)
# =============================================

class MyArtworksView(generics.ListCreateAPIView):
    """
    GET  /api/products/my-artworks/  → Mes œuvres
    POST /api/products/my-artworks/  → Publier une nouvelle œuvre
    """
    permission_classes = [IsArtist]

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ArtworkCreateSerializer
        return ArtworkListSerializer

    def get_queryset(self):
        return Artwork.objects.filter(
            artist=self.request.user
        ).select_related('category').order_by('-created_at')


class ArtworkUpdateDeleteView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/products/<id>/manage/  → Voir
    PUT    /api/products/<id>/manage/  → Modifier
    DELETE /api/products/<id>/manage/  → Supprimer
    """
    permission_classes = [IsArtist, IsOwnerOrAdmin]

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return ArtworkCreateSerializer
        return ArtworkDetailSerializer

    def get_queryset(self):
        return Artwork.objects.filter(artist=self.request.user)

    def destroy(self, request, *args, **kwargs):
        artwork = self.get_object()
        if artwork.status == 'sold':
            return Response(
                {'error': 'Impossible de supprimer une œuvre vendue.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        artwork.delete()
        return Response({'message': 'Œuvre supprimée.'}, status=status.HTTP_204_NO_CONTENT)


# =============================================
# LIKES
# =============================================

class ToggleLikeView(APIView):
    """
    POST /api/products/<id>/like/
    Like ou unlike une œuvre
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            artwork = Artwork.objects.get(pk=pk)
        except Artwork.DoesNotExist:
            return Response({'error': 'Œuvre introuvable.'}, status=404)

        like, created = ArtworkLike.objects.get_or_create(
            user=request.user, artwork=artwork
        )

        if created:
            # Nouveau like → incrémenter
            Artwork.objects.filter(pk=pk).update(likes_count=artwork.likes_count + 1)
            return Response({'liked': True, 'likes_count': artwork.likes_count + 1})
        else:
            # Déjà liké → retirer
            like.delete()
            new_count = max(0, artwork.likes_count - 1)
            Artwork.objects.filter(pk=pk).update(likes_count=new_count)
            return Response({'liked': False, 'likes_count': new_count})


# =============================================
# FAVORIS
# =============================================

class FavoriteListView(generics.ListAPIView):
    """
    GET /api/products/favorites/
    Liste des œuvres favorites de l'utilisateur connecté
    """
    serializer_class   = FavoriteSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Favorite.objects.filter(
            user=self.request.user
        ).select_related('artwork__artist', 'artwork__category')


class ToggleFavoriteView(APIView):
    """
    POST /api/products/<id>/favorite/
    Ajouter/retirer des favoris
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            artwork = Artwork.objects.get(pk=pk)
        except Artwork.DoesNotExist:
            return Response({'error': 'Œuvre introuvable.'}, status=404)

        favorite, created = Favorite.objects.get_or_create(
            user=request.user, artwork=artwork
        )

        if created:
            return Response({'favorited': True, 'message': 'Ajouté aux favoris.'})
        else:
            favorite.delete()
            return Response({'favorited': False, 'message': 'Retiré des favoris.'})


# =============================================
# ADMIN : gestion des œuvres
# =============================================

class AdminArtworkListView(generics.ListAPIView):
    """
    GET /api/products/admin/all/
    Admin : voir toutes les œuvres
    """
    serializer_class   = ArtworkListSerializer
    permission_classes = [IsAdminUser]
    queryset           = Artwork.objects.all().select_related('artist', 'category')


class AdminDeleteArtworkView(generics.DestroyAPIView):
    """
    DELETE /api/products/admin/<id>/delete/
    Admin : supprimer n'importe quelle œuvre
    """
    permission_classes = [IsAdminUser]
    queryset           = Artwork.objects.all()

    def destroy(self, request, *args, **kwargs):
        artwork = self.get_object()
        artwork.delete()
        return Response({'message': 'Œuvre supprimée par l\'admin.'}, status=204)
