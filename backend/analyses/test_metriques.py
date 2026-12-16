import re
from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from analyses.conftest import CERTAIN, DOUTEUX
from analyses.models import Analyse

pytestmark = [pytest.mark.api, pytest.mark.django_db]

JETON = 'jeton-prometheus-de-test'


@pytest.fixture
def prometheus(settings):
    settings.METRIQUES_JETON = JETON
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {JETON}')
    return client


def valeur(texte, metrique):
    """La valeur d'une ligne d'exposition Prometheus, par exemple skinlens_analyses{statut="x"}."""
    trouve = re.search(rf'^{re.escape(metrique)} (\S+)$', texte, re.M)
    return float(trouve.group(1)) if trouve else None


# API-M01 : /metrics n'est lisible qu'avec le jeton de Prometheus, et rien sans jeton configuré
def test_metriques_protegees(settings, prometheus, patient, client_de):
    assert APIClient().get('/metrics').status_code == 403
    assert client_de(patient).get('/metrics').status_code == 403
    assert prometheus.get('/metrics').status_code == 200
    settings.METRIQUES_JETON = ''
    assert prometheus.get('/metrics').status_code == 403


# API-M02 : l'activité métier est exposée : statuts, file, incertaines, délai de 48 h
def test_metriques_metier(prometheus, nouvelle_analyse):
    nouvelle_analyse(CERTAIN)
    douteuse = nouvelle_analyse(DOUTEUX)
    Analyse.objects.filter(pk=douteuse.pk).update(cree_le=timezone.now() - timedelta(hours=50))

    texte = prometheus.get('/metrics').content.decode()

    assert valeur(texte, 'skinlens_analyses{statut="analysee"}') == 2
    assert valeur(texte, 'skinlens_analyses{statut="validee"}') == 0
    assert valeur(texte, 'skinlens_file_attente') == 2
    assert valeur(texte, 'skinlens_file_incertaines') == 1
    assert valeur(texte, 'skinlens_file_hors_delai') == 1


# API-M03 : la santé technique est mesurée : requêtes, codes de réponse, durées
def test_metriques_techniques(prometheus, patient, client_de):
    client_de(patient).get('/api/lesions/')

    texte = prometheus.get('/metrics').content.decode()

    assert 'django_http_responses_total_by_status_total{status="200"}' in texte
    assert 'django_http_requests_latency_seconds_by_view_method_bucket' in texte
