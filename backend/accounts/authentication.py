from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import APIException, AuthenticationFailed

from accounts import clerk
from accounts.services import utilisateur_depuis_jeton


class ServiceAuthIndisponible(APIException):
    status_code = 503
    default_detail = "Service d'authentification indisponible."


class ClerkAuthentication(BaseAuthentication):
    def authenticate(self, request):
        entete = request.headers.get('Authorization', '')
        jeton = entete.removeprefix('Bearer ')
        if not entete.startswith('Bearer ') or not clerk.est_jeton_clerk(jeton):
            return None  # jeton natif : traité par la classe suivante

        try:
            claims = clerk.verifier_jeton(jeton)
            utilisateur = utilisateur_depuis_jeton(claims)
        except clerk.JetonInvalide as erreur:
            raise AuthenticationFailed('Jeton invalide.') from erreur
        except clerk.ClerkIndisponible as erreur:
            raise ServiceAuthIndisponible from erreur

        if not utilisateur.is_active:
            raise AuthenticationFailed('Compte désactivé.')
        return utilisateur, None

    def authenticate_header(self, request):
        return 'Bearer'
