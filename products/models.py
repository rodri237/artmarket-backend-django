"""
ArtMarket - Modèles Produits (Œuvres d'art)

Règle métier cruciale : chaque œuvre physique est UNIQUE.
stock = 1, et on gère les statuts available/reserved/sold.
"""
from django.db import models
from django.conf import settings
from django.utils import timezone
import datetime


class Category(models.Model):
    """Catégorie d'une œuvre (Peinture, Sculpture, etc.)"""
    name        = models.CharField(max_length=100, unique=True)
    slug        = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    image       = models.ImageField(upload_to='categories/', null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name        = 'Catégorie'
        verbose_name_plural = 'Catégories'
        ordering            = ['name']

    def __str__(self):
        return self.name


class Artwork(models.Model):
    """
    Œuvre d'art - le modèle central de la plateforme.

    TYPE : physique (unique, stock=1) ou numérique (téléchargeable)
    STATUT : available → reserved → sold
    """

    # Types d'œuvre
    TYPE_PHYSICAL = 'physical'
    TYPE_DIGITAL  = 'digital'
    TYPE_CHOICES  = [
        (TYPE_PHYSICAL, 'Physique'),
        (TYPE_DIGITAL,  'Numérique'),
    ]

    # Statuts
    STATUS_AVAILABLE = 'available'
    STATUS_RESERVED  = 'reserved'
    STATUS_SOLD      = 'sold'
    STATUS_CHOICES   = [
        (STATUS_AVAILABLE, 'Disponible'),
        (STATUS_RESERVED,  'Réservé'),
        (STATUS_SOLD,      'Vendu'),
    ]

    # Relations
    artist   = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='artworks',
        limit_choices_to={'role': 'artist'},
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        related_name='artworks',
    )

    # Infos de base
    title          = models.CharField(max_length=255)
    description    = models.TextField()
    original_idea  = models.TextField(
        help_text="L'idée originale et l'inspiration de l'artiste"
    )
    price          = models.DecimalField(max_digits=12, decimal_places=2)

    # Dates artistiques
    creation_date   = models.DateField(help_text="Date de création de l'œuvre")
    exposition_date = models.DateField(help_text="Date de première exposition")

    # Type et statut
    artwork_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default=TYPE_PHYSICAL)
    status       = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_AVAILABLE)

    # Images
    image         = models.ImageField(upload_to='artworks/', null=True, blank=True)
    image_url     = models.URLField(blank=True, help_text="URL externe de l'image (alternative)")

    # Fichier numérique (pour les œuvres digitales)
    digital_file = models.FileField(
        upload_to='digital_artworks/',
        null=True, blank=True,
        help_text="Fichier à télécharger (œuvres numériques uniquement)"
    )

    # Statistiques
    likes_count = models.PositiveIntegerField(default=0)
    views_count = models.PositiveIntegerField(default=0)

    # Réservation temporaire (panier)
    reserved_until = models.DateTimeField(
        null=True, blank=True,
        help_text="Date jusqu'à laquelle l'œuvre est réservée dans un panier"
    )
    reserved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='reserved_artworks',
    )

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Œuvre'
        verbose_name_plural = 'Œuvres'
        ordering            = ['-created_at']

    def __str__(self):
        return f"{self.title} — {self.artist.get_full_name()}"

    def is_available(self):
        """Vérifie si l'œuvre est réellement disponible."""
        if self.status == self.STATUS_SOLD:
            return False
        # Si réservée, vérifier si la réservation n'a pas expiré
        if self.status == self.STATUS_RESERVED and self.reserved_until:
            if timezone.now() > self.reserved_until:
                # La réservation a expiré → libérer
                self.status       = self.STATUS_AVAILABLE
                self.reserved_by  = None
                self.reserved_until = None
                self.save(update_fields=['status', 'reserved_by', 'reserved_until'])
                return True
            return False
        return self.status == self.STATUS_AVAILABLE

    def reserve(self, user):
        """
        Réserver l'œuvre pour un utilisateur (panier).
        Durée : 15 minutes.
        """
        if not self.is_available():
            return False
        self.status         = self.STATUS_RESERVED
        self.reserved_by    = user
        self.reserved_until = timezone.now() + datetime.timedelta(minutes=15)
        self.save(update_fields=['status', 'reserved_by', 'reserved_until'])
        return True

    def release(self):
        """Libérer la réservation (retrait du panier)."""
        if self.status == self.STATUS_RESERVED:
            self.status         = self.STATUS_AVAILABLE
            self.reserved_by    = None
            self.reserved_until = None
            self.save(update_fields=['status', 'reserved_by', 'reserved_until'])

    def mark_as_sold(self):
        """Marquer comme vendu après paiement."""
        self.status         = self.STATUS_SOLD
        self.reserved_by    = None
        self.reserved_until = None
        self.save(update_fields=['status', 'reserved_by', 'reserved_until'])

    @property
    def image_display(self):
        """Retourne l'URL de l'image (fichier uploadé ou URL externe)."""
        if self.image:
            return self.image.url
        return self.image_url or ''

    @property
    def commission_amount(self):
        """Montant de la commission plateforme (10%)."""
        from django.conf import settings as django_settings
        rate = getattr(django_settings, 'PLATFORM_COMMISSION_RATE', 0.10)
        return round(float(self.price) * rate, 2)

    @property
    def artist_earnings(self):
        """Gain net de l'artiste après commission."""
        return round(float(self.price) - self.commission_amount, 2)


class ArtworkLike(models.Model):
    """
    Table de jonction entre User et Artwork pour les likes.
    Un utilisateur ne peut liker qu'une seule fois une œuvre.
    """
    user    = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    artwork = models.ForeignKey(Artwork, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'artwork')  # Empêche les doublons
        verbose_name    = 'Like'

    def __str__(self):
        return f"{self.user.username} ❤ {self.artwork.title}"


class Favorite(models.Model):
    """
    Liste de souhaits d'un acheteur.
    """
    user    = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='favorites'
    )
    artwork = models.ForeignKey(Artwork, on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'artwork')
        verbose_name    = 'Favori'

    def __str__(self):
        return f"{self.user.username} → {self.artwork.title}"
