"""
ArtMarket - Vues Comptes

Chaque vue correspond à un endpoint de l'API.
"""
from rest_framework import status, generics
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import User
from .serializers import (
    RegisterSerializer,
    UserProfileSerializer,
    UserPublicSerializer,
    CustomTokenObtainPairSerializer,
)
from .permissions import IsAdminUser


class LoginView(TokenObtainPairView):
    """
    POST /api/auth/login/
    Connexion : retourne access_token + refresh_token + infos user
    """
    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]


class RegisterView(generics.CreateAPIView):
    """
    POST /api/auth/register/
    Inscription d'un nouvel utilisateur
    """
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        return Response({
            'message': f'Bienvenue sur ArtMarket, {user.get_full_name() or user.username} !',
            'user': {
                'id':       user.id,
                'username': user.username,
                'email':    user.email,
                'role':     user.role,
            }
        }, status=status.HTTP_201_CREATED)


class MyProfileView(generics.RetrieveUpdateAPIView):
    """
    GET  /api/auth/me/    → Voir son propre profil
    PUT  /api/auth/me/    → Modifier son profil
    PATCH /api/auth/me/   → Modification partielle
    """
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        # Retourne toujours l'utilisateur connecté
        return self.request.user


class ArtistPublicProfileView(generics.RetrieveAPIView):
    """
    GET /api/auth/artists/<id>/
    Voir le profil public d'un artiste
    """
    serializer_class = UserPublicSerializer
    permission_classes = [AllowAny]
    queryset = User.objects.filter(role='artist', is_banned=False)


class ArtistListView(generics.ListAPIView):
    """
    GET /api/auth/artists/
    Liste de tous les artistes (pour la page de découverte)
    """
    serializer_class = UserPublicSerializer
    permission_classes = [AllowAny]
    queryset = User.objects.filter(role='artist', is_banned=False)


class RequestArtistRoleView(APIView):
    """
    POST /api/auth/request-artist/
    Un acheteur fait une demande pour devenir artiste
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.role == 'artist':
            return Response({'message': 'Vous êtes déjà artiste.'}, status=400)
        if user.artist_request_pending:
            return Response({'message': 'Demande déjà en attente.'}, status=400)

        user.artist_request_pending = True
        user.save()
        return Response({'message': 'Demande envoyée. L\'admin vous validera bientôt.'})


# =============================================
# VUES ADMIN
# =============================================

class AdminUserListView(generics.ListAPIView):
    """
    GET /api/auth/admin/users/
    Admin : liste tous les utilisateurs
    """
    serializer_class = UserProfileSerializer
    permission_classes = [IsAdminUser]
    queryset = User.objects.all().order_by('-date_joined')


class AdminValidateArtistView(APIView):
    """
    POST /api/auth/admin/validate-artist/<user_id>/
    Admin valide ou refuse une demande d'artiste
    """
    permission_classes = [IsAdminUser]

    def post(self, request, user_id):
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'Utilisateur introuvable.'}, status=404)

        action = request.data.get('action')  # 'approve' ou 'reject'

        if action == 'approve':
            user.role = 'artist'
            user.artist_request_pending = False
            user.is_verified_artist = True
            user.save()
            return Response({'message': f'{user.username} est maintenant artiste.'})

        elif action == 'reject':
            user.artist_request_pending = False
            user.save()
            return Response({'message': f'Demande de {user.username} refusée.'})

        return Response({'error': 'Action invalide. Utilisez "approve" ou "reject".'}, status=400)


class AdminBanUserView(APIView):
    """
    POST /api/auth/admin/ban/<user_id>/
    Admin bannit ou débannit un utilisateur
    """
    permission_classes = [IsAdminUser]

    def post(self, request, user_id):
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'Utilisateur introuvable.'}, status=404)

        if user.role == 'admin':
            return Response({'error': 'Impossible de bannir un admin.'}, status=403)

        user.is_banned = not user.is_banned
        user.save()

        action = 'banni' if user.is_banned else 'débanni'
        return Response({'message': f'{user.username} a été {action}.'})
