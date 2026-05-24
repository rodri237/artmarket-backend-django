"""
ArtMarket - URLs du module accounts
Préfixe : /api/auth/
"""
from django.urls import path
from .views import (
    LoginView, RegisterView, MyProfileView,
    ArtistListView, ArtistPublicProfileView,
    RequestArtistRoleView,
    AdminUserListView, AdminValidateArtistView, AdminBanUserView,
)

urlpatterns = [
    # Authentification
    path('login/',    LoginView.as_view(),    name='login'),
    path('register/', RegisterView.as_view(), name='register'),
    path('me/',       MyProfileView.as_view(), name='my-profile'),

    # Artistes
    path('artists/',       ArtistListView.as_view(),         name='artist-list'),
    path('artists/<int:pk>/', ArtistPublicProfileView.as_view(), name='artist-detail'),

    # Devenir artiste
    path('request-artist/', RequestArtistRoleView.as_view(), name='request-artist'),

    # Admin
    path('admin/users/',                        AdminUserListView.as_view(),       name='admin-users'),
    path('admin/validate-artist/<int:user_id>/', AdminValidateArtistView.as_view(), name='admin-validate-artist'),
    path('admin/ban/<int:user_id>/',             AdminBanUserView.as_view(),        name='admin-ban'),
]
