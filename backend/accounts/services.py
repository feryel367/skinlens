from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password

from accounts import clerk

User = get_user_model()


def utilisateur_depuis_jeton(claims):
    """Compte lié au jeton Clerk, créé à la première connexion. Le rôle vient de notre base."""
    clerk_id = claims['sub']
    utilisateur = User.objects.filter(clerk_id=clerk_id).first()
    if utilisateur:
        return utilisateur

    profil = clerk.recuperer_profil(clerk_id)
    utilisateur, _ = User.objects.update_or_create(
        email=profil.email.lower(),
        defaults={
            'clerk_id': clerk_id,
            'first_name': profil.prenom,
            'last_name': profil.nom,
            # L'inscription native ne vérifie pas l'e-mail : le propriétaire prouvé par Google
            # invalide tout mot de passe posé avant lui, et les jetons émis avec.
            'password': make_password(None),
        },
    )
    return utilisateur
