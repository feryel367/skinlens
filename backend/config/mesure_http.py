"""Métriques HTTP pour Prometheus : durée par vue, réponses par code.

Remplace django-prometheus, incompatible avec Django 6.1 ; les noms des métriques sont les mêmes.
"""

import time

from asgiref.sync import iscoroutinefunction, markcoroutinefunction
from prometheus_client import Counter, Histogram

LATENCE = Histogram(
    'django_http_requests_latency_seconds_by_view_method',
    'Durée des requêtes HTTP, par vue et par méthode',
    ['view', 'method'],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30),
)
REPONSES = Counter(
    'django_http_responses_total_by_status',
    'Réponses HTTP, par code',
    ['status'],
)


def nom_de_vue(request):
    route = getattr(request, 'resolver_match', None)
    return (route and route.view_name) or '<non résolue>'


class MesureHttp:
    """Premier middleware de la pile : il mesure tout, en mode synchrone comme asynchrone (ASGI)."""

    sync_capable = True
    async_capable = True

    def __init__(self, get_response):
        self.get_response = get_response
        self.asynchrone = iscoroutinefunction(get_response)
        if self.asynchrone:
            markcoroutinefunction(self)

    def __call__(self, request):
        if self.asynchrone:
            return self.appel_asynchrone(request)
        debut = time.perf_counter()
        reponse = self.get_response(request)
        self.noter(request, reponse, debut)
        return reponse

    async def appel_asynchrone(self, request):
        debut = time.perf_counter()
        reponse = await self.get_response(request)
        self.noter(request, reponse, debut)
        return reponse

    @staticmethod
    def noter(request, reponse, debut):
        LATENCE.labels(nom_de_vue(request), request.method).observe(time.perf_counter() - debut)
        REPONSES.labels(str(reponse.status_code)).inc()
