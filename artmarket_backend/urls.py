"""
ArtMarket - URLs principales
Toutes les routes de l'API sont préfixées par /api/
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    # Interface d'administration Django
    path('admin/', admin.site.urls),

    # API Auth (JWT)
    path('api/auth/', include('accounts.urls')),

    # API Produits / Œuvres
    path('api/products/', include('products.urls')),

    # API Commandes
    path('api/orders/', include('orders.urls')),

    # Rafraîchissement du token JWT
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]

# Servir les fichiers médias en développement
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Route info API
from core.views import api_info
urlpatterns += [path('api/', api_info, name='api-info')]
