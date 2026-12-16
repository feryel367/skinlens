"""En-têtes de sécurité que Django ne pose pas lui-même (constats du scan OWASP ZAP)."""

from django.conf import settings
from django.utils.csp import CSP

CSP_ADMINISTRATION = {
    **settings.SECURE_CSP,
    'script-src': [CSP.SELF, CSP.UNSAFE_INLINE],
    'style-src': [CSP.SELF, CSP.UNSAFE_INLINE],
}

# L'application n'utilise ni caméra, ni micro, ni géolocalisation, ni paiement.
PERMISSIONS = 'camera=(), microphone=(), geolocation=(), payment=(), usb=()'


def entetes_de_securite(get_response):
    def middleware(request):
        reponse = get_response(request)
        reponse.setdefault('Permissions-Policy', PERMISSIONS)
        # Seul notre propre site peut charger nos réponses (images de lésions comprises).
        reponse.setdefault('Cross-Origin-Resource-Policy', 'same-origin')
        if request.path.startswith('/api/'):
            # Données de santé : aucun navigateur ni proxy ne doit en garder une copie.
            reponse['Cache-Control'] = 'no-store'
        return reponse

    return middleware


def csp_administration(get_response):
    """Jazzmin a besoin de scripts et de styles inline : permis sur /admin/ seulement."""

    def middleware(request):
        reponse = get_response(request)
        if request.path.startswith('/admin/'):
            reponse._csp_config = CSP_ADMINISTRATION
        return reponse

    return middleware
