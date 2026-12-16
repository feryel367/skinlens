from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password as valider_mot_de_passe
from django.db import IntegrityError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from accounts.models import Role

User = get_user_model()
EMAIL_PRIS = 'Cet e-mail est déjà utilisé.'


class UtilisateurSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'role']
        read_only_fields = fields


class InscriptionSerializer(serializers.Serializer):
    """Le rôle n'est pas un champ : une inscription publique crée toujours un patient."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)

    def validate_email(self, valeur):
        email = valeur.strip().lower()
        if User.objects.filter(email=email).exists():
            raise serializers.ValidationError(EMAIL_PRIS)
        return email

    def validate_password(self, valeur):
        valider_mot_de_passe(valeur)
        return valeur

    def create(self, validated_data):
        try:
            return User.objects.create_user(**validated_data)
        except IntegrityError as erreur:  # deux inscriptions simultanées
            raise serializers.ValidationError({'email': [EMAIL_PRIS]}) from erreur


class CompteSerializer(serializers.ModelSerializer):
    """Pour l'administrateur : seul l'état actif du compte est modifiable."""

    class Meta:
        model = User
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'role',
            'specialite',
            'is_active',
            'date_joined',
        ]
        read_only_fields = [champ for champ in fields if champ != 'is_active']

    def validate_is_active(self, actif):
        if not actif and self.instance == self.context['request'].user:
            raise serializers.ValidationError('Vous ne pouvez pas désactiver votre propre compte.')
        return actif


class CreationPraticienSerializer(InscriptionSerializer):
    specialite = serializers.CharField(max_length=100)

    def create(self, validated_data):
        return super().create({**validated_data, 'role': Role.PRATICIEN})

    def to_representation(self, instance):
        return CompteSerializer(instance).data


class ConnexionSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        attrs[self.username_field] = attrs[self.username_field].strip().lower()
        return super().validate(attrs)
