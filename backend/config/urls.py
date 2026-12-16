from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path

from config.health import health
from config.metriques import metriques

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health),
    path('metrics', metriques),
    path('api/', include('accounts.urls')),
    path('api/', include('analyses.urls')),
    path('api/', include('audit.urls')),
    path('api/', include('automatisation.urls')),
    path('api/', include('messagerie.urls')),
]


# Les erreurs que Django produit hors de DRF répondent aussi en JSON, comme le reste de l'API,
# sans page HTML (constat ZAP 100001). Le message reste générique : rien sur le fonctionnement.
def erreur(statut, message):
    def vue(request, exception=None):
        return JsonResponse({'detail': message}, status=statut)

    return vue


handler400 = erreur(400, 'Requête invalide.')  # par exemple un en-tête Host non autorisé
handler403 = erreur(403, 'Accès refusé.')
handler404 = erreur(404, 'Introuvable.')
handler500 = erreur(500, 'Erreur interne.')
