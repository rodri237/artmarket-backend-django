"""
ArtMarket - Permissions personnalisées

Ces classes définissent qui peut faire quoi dans l'API.
DRF vérifie ces permissions avant chaque requête.
"""
from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsArtist(BasePermission):
    """Seuls les artistes peuvent accéder."""
    message = "Seuls les artistes peuvent effectuer cette action."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            request.user.role == 'artist' and
            not request.user.is_banned
        )


class IsAdminUser(BasePermission):
    """Seuls les admins peuvent accéder."""
    message = "Seuls les administrateurs peuvent effectuer cette action."

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            (request.user.role == 'admin' or request.user.is_staff)
        )


class IsOwnerOrAdmin(BasePermission):
    """
    L'utilisateur peut modifier uniquement ses propres ressources.
    L'admin peut tout modifier.
    """
    message = "Vous n'avez pas la permission de modifier cette ressource."

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        # L'admin peut tout faire
        if request.user.role == 'admin' or request.user.is_staff:
            return True
        # Sinon, vérifier que c'est le propriétaire
        if hasattr(obj, 'artist'):
            return obj.artist == request.user
        if hasattr(obj, 'buyer'):
            return obj.buyer == request.user
        if hasattr(obj, 'user'):
            return obj.user == request.user
        return obj == request.user


class IsBuyerOrArtist(BasePermission):
    """Les acheteurs ET les artistes (mais pas les non-connectés)."""
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            not request.user.is_banned
        )
