from unittest.mock import patch

import pytest
from django.db import OperationalError


# API-SANTE01
@pytest.mark.api
@pytest.mark.django_db
def test_health_ok_quand_la_base_repond(client, settings):
    settings.REDIS_URL = ''  # temps réel en mémoire (un seul processus)
    reponse = client.get('/api/health/')

    assert reponse.status_code == 200
    assert reponse.json() == {'status': 'ok', 'temps_reel': 'memoire'}


# API-SANTE03 : Redis injoignable dégrade le direct sans arrêter l'API (sonde toujours à 200)
@pytest.mark.api
@pytest.mark.django_db
def test_health_redis_en_panne(client, settings):
    settings.REDIS_URL = 'redis://127.0.0.1:1/0'  # port fermé
    reponse = client.get('/api/health/')

    assert reponse.status_code == 200
    assert reponse.json() == {'status': 'ok', 'temps_reel': 'degrade'}


# API-SANTE02
@pytest.mark.api
def test_health_503_quand_la_base_est_en_panne(client):
    with patch('config.health.connection.cursor', side_effect=OperationalError):
        reponse = client.get('/api/health/')

    assert reponse.status_code == 503
    assert reponse.json() == {'status': 'indisponible'}


# API-SEC01 : en-têtes de sécurité présents sur chaque réponse (constats DAST)
@pytest.mark.api
@pytest.mark.django_db
def test_en_tetes_de_securite(client):
    reponse = client.get('/api/health/')

    assert "frame-ancestors 'none'" in reponse['Content-Security-Policy']
    assert "default-src 'self'" in reponse['Content-Security-Policy']
    assert reponse['X-Frame-Options'] == 'DENY'
    assert reponse['X-Content-Type-Options'] == 'nosniff'
    assert 'camera=()' in reponse['Permissions-Policy']
    assert reponse['Cross-Origin-Resource-Policy'] == 'same-origin'
    assert reponse['Cache-Control'] == 'no-store'


# API-SEC02 : cookie CSRF de l'administration hors de portée de JavaScript (constat DAST ZAP 10010)
@pytest.mark.api
@pytest.mark.django_db
def test_cookie_csrf_httponly(client):
    reponse = client.get('/admin/login/')

    assert reponse.cookies['csrftoken']['httponly']


# API-SEC04 : les erreurs hors DRF répondent en JSON, sans page HTML (constat ZAP actif 100001)
@pytest.mark.api
@pytest.mark.django_db
@pytest.mark.parametrize(
    ('options', 'statut', 'message'),
    [
        ({'path': '/api/9032632752011604045'}, 404, 'Introuvable.'),
        # Sonde « cloud metadata » de ZAP : en-tête Host forgé, refusé par ALLOWED_HOSTS.
        ({'path': '/latest/meta-data/', 'HTTP_HOST': '169.254.169.254'}, 400, 'Requête invalide.'),
    ],
)
def test_erreurs_en_json(client, options, statut, message):
    reponse = client.get(**options)

    assert reponse.status_code == statut
    assert reponse['Content-Type'] == 'application/json'
    assert reponse.json() == {'detail': message}


# API-SANTE03 : la sonde n'accepte que GET et HEAD (constat SonarQube S3752)
@pytest.mark.api
@pytest.mark.django_db
def test_health_lecture_seule(client):
    assert client.head('/api/health/').status_code == 200
    assert client.post('/api/health/').status_code == 405


# API-SEC02 : les scripts intégrés de Jazzmin ne sont permis que sur /admin/, jamais sur l'API
@pytest.mark.api
@pytest.mark.django_db
def test_csp_assouplie_sur_l_administration_seulement(client):
    admin = client.get('/admin/login/')['Content-Security-Policy']
    api = client.get('/api/health/')['Content-Security-Policy']

    assert "script-src 'self' 'unsafe-inline'" in admin
    assert "frame-ancestors 'none'" in admin  # le reste de la politique reste en vigueur
    assert 'unsafe-inline' not in api
