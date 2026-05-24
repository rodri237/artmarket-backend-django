# ArtMarket - Backend Django REST API

Marketplace d'art africain contemporain — Backend API

## Structure du projet

```
artmarket_backend/
├── artmarket_backend/   # Configuration Django (settings, urls)
├── accounts/            # Authentification, utilisateurs, rôles
├── products/            # Œuvres d'art, catégories, likes, favoris
├── orders/              # Panier, commandes, paiements
├── core/                # Utilitaires, commandes de gestion
├── media/               # Fichiers uploadés (images des œuvres)
├── static/              # Fichiers statiques
├── manage.py
├── requirements.txt
├── .env                 # Variables d'environnement (ne pas committer !)
└── README.md
```

## Installation & Lancement

### 1. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 2. Configurer l'environnement
```bash
cp .env.example .env
# Modifier .env selon vos paramètres
```

### 3. Appliquer les migrations
```bash
python manage.py migrate
```

### 4. Peupler la base de données (données de démo)
```bash
python manage.py seed_data
```

### 5. Lancer le serveur
```bash
python manage.py runserver
```

L'API est disponible sur : **http://127.0.0.1:8000/api/**
L'admin Django est sur : **http://127.0.0.1:8000/admin/**

## Comptes de démonstration

| Rôle     | Email                    | Mot de passe |
|----------|--------------------------|--------------|
| Artiste  | artist1@example.com      | artist123    |
| Acheteur | buyer1@example.com       | buyer123     |
| Admin    | admin@artmarket.com      | admin123     |

## Endpoints API principaux

### Authentification
| Méthode | Endpoint              | Description                |
|---------|-----------------------|----------------------------|
| POST    | /api/auth/login/      | Connexion (retourne JWT)   |
| POST    | /api/auth/register/   | Inscription                |
| GET     | /api/auth/me/         | Mon profil                 |
| PUT     | /api/auth/me/         | Modifier mon profil        |

### Œuvres (Catalogue)
| Méthode | Endpoint                      | Description                         |
|---------|-------------------------------|-------------------------------------|
| GET     | /api/products/                | Catalogue (avec filtres)            |
| GET     | /api/products/{id}/           | Fiche produit                       |
| GET     | /api/products/categories/     | Liste des catégories                |
| GET     | /api/products/my-artworks/    | Mes œuvres (artiste)                |
| POST    | /api/products/my-artworks/    | Publier une œuvre (artiste)         |
| DELETE  | /api/products/{id}/manage/    | Supprimer une œuvre (artiste)       |
| POST    | /api/products/{id}/like/      | Liker/unliker                       |
| POST    | /api/products/{id}/favorite/  | Ajouter/retirer des favoris         |

### Commandes & Panier
| Méthode | Endpoint                        | Description                    |
|---------|---------------------------------|--------------------------------|
| GET     | /api/orders/cart/               | Voir mon panier                |
| POST    | /api/orders/cart/add/           | Ajouter au panier              |
| DELETE  | /api/orders/cart/{id}/remove/   | Retirer du panier              |
| POST    | /api/orders/checkout/           | Passer la commande             |
| GET     | /api/orders/                    | Mon historique de commandes    |

## Architecture technique

- **Authentification** : JWT (JSON Web Tokens) via `djangorestframework-simplejwt`
- **Base de données** : SQLite (dev) / PostgreSQL (prod)
- **Unicité des œuvres** : Système de réservation temporaire (15 min) + verrou `select_for_update()`
- **Commission** : 10% calculée automatiquement à chaque vente
- **CORS** : Configuré pour accepter les requêtes du frontend

## Connexion Frontend → Backend

Dans le fichier JavaScript du frontend, remplacer l'URL de base :
```javascript
const API_BASE = 'http://127.0.0.1:8000/api';

// Exemple : connexion
const response = await fetch(`${API_BASE}/auth/login/`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ username: 'email@example.com', password: 'motdepasse' })
});
const data = await response.json();
// data.access  → token JWT à stocker
// data.user    → infos de l'utilisateur
```
