"""
ArtMarket - Modèles Comptes Utilisateurs

On étend le modèle User de Django pour ajouter
nos champs spécifiques (rôle, biographie, etc.)
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Modèle utilisateur personnalisé.
    On hérite d'AbstractUser pour garder toutes les
    fonctionnalités Django (auth, admin, permissions).
    """

    # Rôles possibles
    ROLE_BUYER  = 'buyer'
    ROLE_ARTIST = 'artist'
    ROLE_ADMIN  = 'admin'

    ROLE_CHOICES = [
        (ROLE_BUYER,  'Acheteur'),
        (ROLE_ARTIST, 'Artiste'),
        (ROLE_ADMIN,  'Administrateur'),
    ]

    # Tout utilisateur commence comme acheteur
    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        default=ROLE_BUYER,
    )

    # Champs supplémentaires
    bio       = models.TextField(blank=True, help_text="Biographie (surtout pour les artistes)")
    avatar    = models.ImageField(upload_to='avatars/', null=True, blank=True)
    phone     = models.CharField(max_length=20, blank=True)
    city      = models.CharField(max_length=100, blank=True)
    country   = models.CharField(max_length=100, blank=True, default='Côte d\'Ivoire')
    is_banned = models.BooleanField(default=False, help_text="Banni par l'admin")

    # Pour les artistes : demande de vérification
    is_verified_artist = models.BooleanField(
        default=False,
        help_text="Artiste vérifié par l'admin"
    )
    artist_request_pending = models.BooleanField(
        default=False,
        help_text="Demande 'Devenir Artiste' en attente de validation"
    )

    class Meta:
        verbose_name = 'Utilisateur'
        verbose_name_plural = 'Utilisateurs'

    def __str__(self):
        return f"{self.get_full_name()} ({self.role})"

    @property
    def is_artist(self):
        return self.role == self.ROLE_ARTIST

    @property
    def is_buyer(self):
        return self.role in [self.ROLE_BUYER, self.ROLE_ARTIST]

    @property
    def is_admin_user(self):
        return self.role == self.ROLE_ADMIN or self.is_staff
