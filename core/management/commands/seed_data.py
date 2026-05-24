"""
ArtMarket - Commande de peuplement de la base de données
Usage : python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from products.models import Category, Artwork

User = get_user_model()

class Command(BaseCommand):
    help = 'Peuple la base de données avec des données de démonstration'

    def handle(self, *args, **kwargs):
        self.stdout.write('Création des données ArtMarket...')

        categories_data = [
            {'name': 'Peinture',         'slug': 'peinture'},
            {'name': 'Sculpture',        'slug': 'sculpture'},
            {'name': 'Art Plastique',    'slug': 'art-plastique'},
            {'name': 'Art Contemporain', 'slug': 'art-contemporain'},
            {'name': 'Poésie',           'slug': 'poesie'},
        ]
        categories = {}
        for cat_data in categories_data:
            cat, created = Category.objects.get_or_create(slug=cat_data['slug'], defaults=cat_data)
            categories[cat.slug] = cat
            self.stdout.write(f'  Catégorie "{cat.name}" {"créée" if created else "existe déjà"}')

        users_data = [
            {'username':'marie_dubois','email':'artist1@example.com','first_name':'Marie','last_name':'Dubois','password':'artist123','role':'artist','is_verified_artist':True},
            {'username':'pierre_martin','email':'artist2@example.com','first_name':'Pierre','last_name':'Martin','password':'artist123','role':'artist','is_verified_artist':True},
            {'username':'sophie_laurent','email':'buyer1@example.com','first_name':'Sophie','last_name':'Laurent','password':'buyer123','role':'buyer'},
            {'username':'admin_artmarket','email':'admin@artmarket.com','first_name':'Admin','last_name':'ArtMarket','password':'admin123','role':'admin','is_staff':True,'is_superuser':True},
        ]

        users = {}
        for u in users_data:
            password     = u.pop('password')
            is_staff     = u.pop('is_staff', False)
            is_superuser = u.pop('is_superuser', False)
            user, created = User.objects.get_or_create(email=u['email'], defaults={**u,'is_staff':is_staff,'is_superuser':is_superuser})
            if created:
                user.set_password(password)
                user.save()
            users[user.email] = user
            self.stdout.write(f'  User "{user.get_full_name()}" {"créé" if created else "existe"}')

        artworks_data = [
            {'title':'Symphonie en Bleu','artist_email':'artist1@example.com','category_slug':'peinture','description':'Une œuvre abstraite capturant le mouvement.','original_idea':'Inspirée des nuits de Lagos.','price':1200,'creation_date':'2023-05-10','exposition_date':'2024-01-15','image_url':'https://images.unsplash.com/photo-1549490349-8643362247b5?w=800'},
            {'title':'Harmonie Chromatique','artist_email':'artist2@example.com','category_slug':'peinture','description':'Peinture explorant les relations entre couleurs.','original_idea':'Hommage au Sahel.','price':1800,'creation_date':'2023-08-03','exposition_date':'2024-02-20','image_url':'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=800'},
            {'title':'Fragments de Réalité','artist_email':'artist1@example.com','category_slug':'art-plastique','description':'Art plastique mêlant différents matériaux.','original_idea':'Identités de la femme africaine.','price':2200,'creation_date':'2023-11-15','exposition_date':'2024-03-01','image_url':'https://images.unsplash.com/photo-1573521193826-58c7dc2e13e3?w=800'},
            {'title':'Installation Lumineuse','artist_email':'artist2@example.com','category_slug':'art-contemporain','description':'Installation jouant lumière et ombres.','original_idea':'Lumière dans les mégalopoles africaines.','price':5000,'creation_date':'2024-01-20','exposition_date':'2024-04-10','image_url':'https://images.unsplash.com/photo-1594608661623-aa0bd3a69d98?w=800'},
            {'title':'Vers l\'Infini','artist_email':'artist1@example.com','category_slug':'poesie','description':'Recueil de poèmes sur l\'amour et la nature.','original_idea':'Voyage poétique des griots.','price':25,'creation_date':'2024-03-05','exposition_date':'2024-04-15','artwork_type':'digital','image_url':'https://images.unsplash.com/photo-1481627834876-b7833e8f5570?w=800'},
            {'title':'L\'Éternité Figée','artist_email':'artist2@example.com','category_slug':'sculpture','description':'Sculpture en bronze, fluidité du temps.','original_idea':'Masques Yoruba contemporains.','price':3500,'creation_date':'2023-02-10','exposition_date':'2024-06-30','image_url':'https://images.unsplash.com/photo-1559128010-7c1ad6e1b6a5?w=800'},
        ]

        for aw in artworks_data:
            artist   = users.get(aw.pop('artist_email'))
            category = categories.get(aw.pop('category_slug'))
            art_type = aw.pop('artwork_type', 'physical')
            artwork, created = Artwork.objects.get_or_create(
                title=aw['title'], artist=artist,
                defaults={**aw, 'category': category, 'artwork_type': art_type}
            )
            self.stdout.write(f'  Œuvre "{artwork.title}" {"créée" if created else "existe"}')

        self.stdout.write(self.style.SUCCESS('\nDonnées créées ! Comptes : artist1@example.com/artist123 | buyer1@example.com/buyer123 | admin@artmarket.com/admin123'))
