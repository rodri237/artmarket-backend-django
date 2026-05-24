from django.contrib import admin
from .models import Category, Artwork, ArtworkLike, Favorite

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display  = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Artwork)
class ArtworkAdmin(admin.ModelAdmin):
    list_display  = ['title', 'artist', 'category', 'price', 'status', 'artwork_type', 'created_at']
    list_filter   = ['status', 'artwork_type', 'category']
    search_fields = ['title', 'artist__username', 'artist__first_name']
    readonly_fields = ['likes_count', 'views_count', 'reserved_until']

admin.site.register(ArtworkLike)
admin.site.register(Favorite)
