import pytest


@pytest.fixture(autouse=True)
def hachage_rapide(settings):
    """PBKDF2 est lent exprès, contre la force brute : inutile dans les tests."""
    settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']


@pytest.fixture(autouse=True)
def sans_n8n(settings):
    """Les tests ne dépendent pas du .env local : pas de n8n, Django analyse tout de suite."""
    settings.N8N_WEBHOOK_URL = ''
    settings.AUTOMATISATION_SECRET = ''
    settings.ORCHESTRATION_N8N = False
