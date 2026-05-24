"""
ArtMarket - Serializers Comptes

Les serializers transforment les objets Python/Django
en JSON (pour l'API) et vice-versa.
"""
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth.password_validation import validate_password
from .models import User


class UserPublicSerializer(serializers.ModelSerializer):
    """
    Informations publiques d'un utilisateur (visible par tous).
    On n'expose jamais le mot de passe ou l'email ici.
    """
    full_name = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = ['id', 'full_name', 'username', 'bio', 'avatar',
                  'city', 'country', 'is_verified_artist', 'role']

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username


class UserProfileSerializer(serializers.ModelSerializer):
    """
    Profil complet d'un utilisateur (visible par lui-même seulement).
    """
    full_name = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = ['id', 'full_name', 'username', 'email', 'first_name',
                  'last_name', 'bio', 'avatar', 'phone', 'city', 'country',
                  'role', 'is_verified_artist', 'artist_request_pending',
                  'date_joined']
        read_only_fields = ['id', 'role', 'is_verified_artist', 'date_joined']

    def get_full_name(self, obj):
        return obj.get_full_name() or obj.username


class RegisterSerializer(serializers.ModelSerializer):
    """
    Serializer pour l'inscription d'un nouvel utilisateur.
    """
    password  = serializers.CharField(write_only=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, label="Confirmer le mot de passe")

    class Meta:
        model  = User
        fields = ['username', 'email', 'first_name', 'last_name',
                  'password', 'password2', 'role']

    def validate(self, data):
        # Vérifier que les deux mots de passe correspondent
        if data['password'] != data['password2']:
            raise serializers.ValidationError({"password": "Les mots de passe ne correspondent pas."})
        # Un utilisateur ne peut s'inscrire qu'en tant qu'acheteur ou artiste
        if data.get('role') not in [User.ROLE_BUYER, User.ROLE_ARTIST]:
            data['role'] = User.ROLE_BUYER
        return data

    def create(self, validated_data):
        # Retirer password2 avant la création
        validated_data.pop('password2')
        password = validated_data.pop('password')

        # Créer l'utilisateur avec le mot de passe hashé
        user = User(**validated_data)
        user.set_password(password)  # Hash automatique
        user.save()
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Serializer JWT personnalisé : on ajoute les infos
    de l'utilisateur directement dans la réponse de connexion.
    """
    def validate(self, attrs):
        data = super().validate(attrs)

        # Vérifier si l'utilisateur est banni
        if self.user.is_banned:
            raise serializers.ValidationError("Votre compte a été suspendu.")

        # Ajouter les infos utiles au frontend
        data['user'] = {
            'id':       self.user.id,
            'username': self.user.username,
            'email':    self.user.email,
            'name':     self.user.get_full_name() or self.user.username,
            'role':     self.user.role,
            'is_verified_artist': self.user.is_verified_artist,
        }
        return data
