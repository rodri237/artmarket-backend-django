"""
ArtMarket - Modèles Commandes & Paiements

Une commande peut contenir plusieurs œuvres (panier).
Chaque item de commande déclenche le calcul de commission.
"""
from django.db import models
from django.conf import settings
import uuid


def generate_order_number():
    """Génère un numéro de commande unique : INV-XXXXXXXX"""
    return f"INV-{uuid.uuid4().hex[:10].upper()}"


class Order(models.Model):
    """
    Commande d'un acheteur.
    Créée au moment du paiement, pas au moment du panier.
    """

    STATUS_PENDING   = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_SHIPPED   = 'shipped'
    STATUS_DELIVERED = 'delivered'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_PENDING,   'En attente'),
        (STATUS_CONFIRMED, 'Confirmée'),
        (STATUS_SHIPPED,   'Expédiée'),
        (STATUS_DELIVERED, 'Livrée'),
        (STATUS_CANCELLED, 'Annulée'),
    ]

    PAYMENT_CARD   = 'card'
    PAYMENT_WAVE   = 'wave'
    PAYMENT_ORANGE = 'orange_money'
    PAYMENT_MTN    = 'mtn_money'

    PAYMENT_CHOICES = [
        (PAYMENT_CARD,   'Carte bancaire'),
        (PAYMENT_WAVE,   'Wave'),
        (PAYMENT_ORANGE, 'Orange Money'),
        (PAYMENT_MTN,    'MTN Mobile Money'),
    ]

    # Identifiant unique lisible par l'humain
    order_number = models.CharField(
        max_length=20,
        unique=True,
        default=generate_order_number,
        editable=False,
    )

    # Relations
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,  # On ne supprime pas une commande si l'user est supprimé
        related_name='orders',
    )

    # Statut et paiement
    status         = models.CharField(max_length=15, choices=STATUS_CHOICES, default=STATUS_CONFIRMED)
    payment_method = models.CharField(max_length=15, choices=PAYMENT_CHOICES, default=PAYMENT_CARD)

    # Montants
    subtotal          = models.DecimalField(max_digits=12, decimal_places=2)
    total_commission  = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_with_tax    = models.DecimalField(max_digits=12, decimal_places=2)

    # Adresse de livraison
    shipping_address = models.TextField(blank=True)
    shipping_city    = models.CharField(max_length=100, blank=True)
    shipping_country = models.CharField(max_length=100, blank=True, default='Côte d\'Ivoire')

    # Suivi livraison
    tracking_number  = models.CharField(max_length=100, blank=True)
    shipped_at       = models.DateTimeField(null=True, blank=True)
    delivered_at     = models.DateTimeField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name        = 'Commande'
        verbose_name_plural = 'Commandes'
        ordering            = ['-created_at']

    def __str__(self):
        return f"Commande {self.order_number} — {self.buyer.get_full_name()}"


class OrderItem(models.Model):
    """
    Un article dans une commande.
    On duplique le prix au moment de l'achat (prix figé).
    """
    order   = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    artwork = models.ForeignKey(
        'products.Artwork',
        on_delete=models.PROTECT,  # Protéger : on garde la trace même si l'œuvre est supprimée
        related_name='order_items',
    )

    # Prix figé au moment de l'achat
    price_at_purchase  = models.DecimalField(max_digits=12, decimal_places=2)
    commission_amount  = models.DecimalField(max_digits=12, decimal_places=2)
    artist_earnings    = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        verbose_name = 'Article de commande'

    def __str__(self):
        return f"{self.artwork.title} — {self.price_at_purchase}€"


class CartItem(models.Model):
    """
    Panier temporaire d'un utilisateur.
    Les œuvres sont réservées 15 minutes maximum.
    """
    user    = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cart_items',
    )
    artwork = models.ForeignKey(
        'products.Artwork',
        on_delete=models.CASCADE,
        related_name='in_carts',
    )
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'artwork')  # Une œuvre une seule fois par panier
        verbose_name    = 'Article du panier'

    def __str__(self):
        return f"Panier de {self.user.username} — {self.artwork.title}"
