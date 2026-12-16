import time
from types import SimpleNamespace
from unittest.mock import Mock

import jwt
import pytest
import requests
from cryptography.hazmat.primitives.asymmetric import rsa
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from accounts import clerk
from accounts.models import Role

User = get_user_model()
ISSUER = 'https://test.clerk.accounts.dev'
ORIGINE = 'http://localhost:5173'
URL = '/api/moi/'
pytestmark = [pytest.mark.api, pytest.mark.django_db]

CLE = rsa.generate_private_key(public_exponent=65537, key_size=2048)
AUTRE_CLE = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PROFIL = clerk.ProfilClerk(email='Sara@Exemple.tn', prenom='Sara', nom='Ben Ali')


def jeton(cle=CLE, algorithme='RS256', **surcharges):
    maintenant = int(time.time())
    claims = {
        'sub': 'user_123',
        'iss': ISSUER,
        'iat': maintenant,
        'exp': maintenant + 60,
        'azp': ORIGINE,
        **surcharges,
    }
    return jwt.encode(claims, cle, algorithm=algorithme)


def appeler(valeur):
    return APIClient().get(URL, headers={'Authorization': f'Bearer {valeur}'})


@pytest.fixture(autouse=True)
def clerk_simule(settings, monkeypatch):
    settings.CLERK_ISSUER = ISSUER
    settings.CLERK_AUTHORIZED_PARTIES = [ORIGINE]
    cle_publique = SimpleNamespace(key=CLE.public_key())
    client = SimpleNamespace(get_signing_key_from_jwt=lambda _: cle_publique)
    monkeypatch.setattr(clerk, '_client_jwks', lambda: client)
    profil = Mock(return_value=PROFIL)
    monkeypatch.setattr(clerk, 'recuperer_profil', profil)
    return profil


# API-A01 : ordre des contrôles, l'identité d'abord
def test_sans_jeton_401():
    assert APIClient().get(URL).status_code == 401


# API-A02
def test_premiere_connexion_cree_un_patient():
    reponse = appeler(jeton())

    assert reponse.status_code == 200
    assert reponse.json()['email'] == 'sara@exemple.tn'
    assert reponse.json()['role'] == Role.PATIENT
    assert not User.objects.get().has_usable_password()


# API-A03
def test_connexions_suivantes_sans_rappeler_clerk(clerk_simule):
    appeler(jeton())
    appeler(jeton())

    assert clerk_simule.call_count == 1
    assert User.objects.count() == 1


# API-A04 : sécurité
def test_un_role_dans_le_jeton_est_ignore():
    assert appeler(jeton(role='admin')).json()['role'] == Role.PATIENT


# API-A05
def test_compte_cree_par_admin_garde_son_role():
    User.objects.create_user('sara@exemple.tn', 'x-solide-123', role=Role.PRATICIEN)

    assert appeler(jeton()).json()['role'] == Role.PRATICIEN
    assert User.objects.count() == 1


# API-A05b : sécurité (compte pré-créé avec l'e-mail d'une autre personne)
def test_liaison_google_invalide_le_mot_de_passe_et_ses_jetons():
    utilisateur = User.objects.create_user('sara@exemple.tn', 'x-solide-123')
    ancien_jeton = str(AccessToken.for_user(utilisateur))

    appeler(jeton())

    utilisateur.refresh_from_db()
    assert not utilisateur.has_usable_password()
    assert appeler(ancien_jeton).status_code == 401


# API-A06 à A11 : jetons refusés
@pytest.mark.parametrize(
    'mauvais_jeton',
    [
        pytest.param(lambda: 'nimporte-quoi', id='illisible'),
        pytest.param(lambda: jeton(cle=AUTRE_CLE), id='mauvaise-signature'),
        pytest.param(lambda: jeton(exp=int(time.time()) - 60), id='expire'),
        pytest.param(lambda: jeton(iss='https://pirate.example'), id='mauvais-emetteur'),
        pytest.param(lambda: jeton(azp='https://pirate.example'), id='mauvaise-origine'),
        pytest.param(lambda: jeton(cle=None, algorithme='none'), id='sans-signature'),
    ],
)
def test_jeton_refuse_401(mauvais_jeton):
    assert appeler(mauvais_jeton()).status_code == 401
    assert User.objects.count() == 0


# API-A12
def test_compte_desactive_401():
    appeler(jeton())
    User.objects.update(is_active=False)

    assert appeler(jeton()).status_code == 401


# API-A13 : fiabilité
def test_clerk_injoignable_503(monkeypatch):
    def panne(_):
        raise jwt.PyJWKClientConnectionError('panne')

    monkeypatch.setattr(
        clerk, '_client_jwks', lambda: SimpleNamespace(get_signing_key_from_jwt=panne)
    )

    assert appeler(jeton()).status_code == 503


# API-A14
def test_email_non_verifie_401(clerk_simule):
    clerk_simule.side_effect = clerk.JetonInvalide

    assert appeler(jeton()).status_code == 401


# --- Lecture du profil Clerk (réponse HTTP simulée) ---
PROFIL_BRUT = {
    'first_name': 'Sara',
    'last_name': None,
    'primary_email_address_id': 'e1',
    'email_addresses': [
        {
            'id': 'e1',
            'email_address': 'sara@exemple.tn',
            'verification': {'status': 'verified'},
        },
    ],
}


@pytest.fixture
def vrai_recuperer_profil():
    # La fixture autouse remplace la fonction : on garde ici l'originale.
    return RECUPERER_PROFIL


RECUPERER_PROFIL = clerk.recuperer_profil


# IT-A01
@pytest.mark.integration
def test_profil_verifie(monkeypatch, settings, vrai_recuperer_profil):
    settings.CLERK_SECRET_KEY = 'sk_test'
    monkeypatch.setattr(clerk.requests, 'get', Mock(return_value=Mock(json=lambda: PROFIL_BRUT)))

    assert vrai_recuperer_profil('user_123') == clerk.ProfilClerk('sara@exemple.tn', 'Sara', '')


# IT-A02 : échec attendu
@pytest.mark.integration
@pytest.mark.parametrize('verification', [{'status': 'unverified'}, None])
def test_profil_non_verifie(monkeypatch, settings, vrai_recuperer_profil, verification):
    settings.CLERK_SECRET_KEY = 'sk_test'
    adresse = {**PROFIL_BRUT['email_addresses'][0], 'verification': verification}
    brut = {**PROFIL_BRUT, 'email_addresses': [adresse]}
    monkeypatch.setattr(clerk.requests, 'get', Mock(return_value=Mock(json=lambda: brut)))

    with pytest.raises(clerk.JetonInvalide):
        vrai_recuperer_profil('user_123')


# IT-A03 : propagation d'erreur
@pytest.mark.integration
def test_api_clerk_en_panne(monkeypatch, settings, vrai_recuperer_profil):
    settings.CLERK_SECRET_KEY = 'sk_test'
    monkeypatch.setattr(clerk.requests, 'get', Mock(side_effect=requests.ConnectionError))

    with pytest.raises(clerk.ClerkIndisponible):
        vrai_recuperer_profil('user_123')
