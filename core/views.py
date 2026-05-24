"""
ArtMarket - Vue Core : informations générales de l'API
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from products.models import Artwork, Category
from accounts.models import User
from orders.models import Order

@api_view(['GET'])
@permission_classes([AllowAny])
def api_info(request):
    """
    GET /api/
    Informations générales sur l'API ArtMarket
    """
    return Response({
        'name':    'ArtMarket API',
        'version': '1.0.0',
        'description': 'API de la marketplace d\'art africain contemporain',
        'stats': {
            'artworks':  Artwork.objects.filter(status='available').count(),
            'artists':   User.objects.filter(role='artist').count(),
            'buyers':    User.objects.filter(role='buyer').count(),
            'orders':    Order.objects.count(),
            'categories': Category.objects.count(),
        },
        'endpoints': {
            'auth':     '/api/auth/',
            'products': '/api/products/',
            'orders':   '/api/orders/',
            'admin':    '/admin/',
        }
    })
