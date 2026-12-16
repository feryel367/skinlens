"""Accès à Clerk : le seul fichier du projet qui connaît ce service externe."""

from dataclasses import dataclass
from functools import lru_cache

import jwt
import requests
from django.conf import settings


class JetonInvalide(Exception):
    pass


class ClerkIndisponible(Exception):
    pass


@dataclass(frozen=True)
class ProfilClerk:
    email: str
    prenom: str
    nom: str


@lru_cache(maxsize=1)
def _client_jwks():
    # Clés gardées 1 h : une clé inconnue (rotation chez Clerk) force un rechargement.
    return jwt.PyJWKClient(
        f'{settings.CLERK_ISSUER}/.well-known/jwks.json', timeout=5, cache_keys=True, lifespan=3600
    )


def est_jeton_clerk(jeton):
    """Aiguillage seulement : ce contenu non vérifié ne donne aucun droit."""
    try:
        contenu = jwt.decode(jeton, options={'verify_signature': False})
    except jwt.PyJWTError:
        return False
    return contenu.get('iss') == settings.CLERK_ISSUER


def verifier_jeton(jeton):
    """Vérifie signature, émetteur, expiration et origine ; renvoie le contenu du jeton."""
    try:
        cle = _client_jwks().get_signing_key_from_jwt(jeton).key
        claims = jwt.decode(
            jeton,
            cle,
            algorithms=['RS256'],
            issuer=settings.CLERK_ISSUER,
            leeway=5,
            options={'require': ['exp', 'iat', 'iss', 'sub']},
        )
    except jwt.PyJWKClientConnectionError as erreur:
        raise ClerkIndisponible from erreur
    except jwt.PyJWTError as erreur:
        raise JetonInvalide from erreur

    origine = claims.get('azp')
    if origine and origine not in settings.CLERK_AUTHORIZED_PARTIES:
        raise JetonInvalide
    return claims


def recuperer_profil(clerk_id):
    """Lit le profil chez Clerk ; refuse un e-mail principal non vérifié."""
    try:
        reponse = requests.get(
            f'https://api.clerk.com/v1/users/{clerk_id}',
            headers={'Authorization': f'Bearer {settings.CLERK_SECRET_KEY}'},
            timeout=5,
        )
        reponse.raise_for_status()
    except requests.RequestException as erreur:
        raise ClerkIndisponible from erreur

    donnees = reponse.json()
    principal = next(
        (e for e in donnees['email_addresses'] if e['id'] == donnees['primary_email_address_id']),
        None,
    )
    if principal is None or (principal.get('verification') or {}).get('status') != 'verified':
        raise JetonInvalide
    return ProfilClerk(
        email=principal['email_address'],
        prenom=donnees.get('first_name') or '',
        nom=donnees.get('last_name') or '',
    )
