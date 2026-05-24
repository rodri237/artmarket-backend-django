from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display  = ['username', 'email', 'get_full_name', 'role', 'is_verified_artist', 'is_banned']
    list_filter   = ['role', 'is_verified_artist', 'is_banned']
    search_fields = ['username', 'email', 'first_name', 'last_name']

    fieldsets = UserAdmin.fieldsets + (
        ('ArtMarket', {
            'fields': ('role', 'bio', 'avatar', 'phone', 'city', 'country',
                       'is_verified_artist', 'artist_request_pending', 'is_banned')
        }),
    )
