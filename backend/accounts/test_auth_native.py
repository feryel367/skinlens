import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

from accounts.models import Role
from accounts.views import COOKIE_REFRESH

User = get_user_model()
pytestmark = [pytest.mark.api, pytest.mark.django_db]

INSCRIPTION = '/api/auth/inscription/'
CONNEXION = '/api/auth/connexion/'
RAFRAICHIR = '/api/auth/rafraichir/'
DECONNEXION = '/api/auth/deconnexion/'
MOI = '/api/moi/'
MDP = 'Lentille-derme-42'
VALIDE = {'email': 'sara@exemple.tn', 'password': MDP, 'first_name': 'Sara', 'last_name': 'Ali'}


@pytest.fixture(autouse=True)
def vider_le_compteur_de_requetes():
    cache.clear()


@pytest.fixture
def api():
    return APIClient()


def moi(jeton):
    return APIClient().get(MOI, headers={'Authorization': f'Bearer {jeton}'})


# API-N01
def test_inscription_cree_un_patient_connecte(api):
    reponse = api.post(INSCRIPTION, VALIDE, format='json')

    assert reponse.status_code == 201
    assert moi(reponse.json()['access']).json()['role'] == Role.PATIENT


# API-N02 : sécurité
def test_inscription_ignore_un_role_envoye(api):
    api.post(INSCRIPTION, {**VALIDE, 'role': 'admin', 'is_staff': True}, format='json')

    utilisateur = User.objects.get()
    assert utilisateur.role == Role.PATIENT
    assert utilisateur.is_staff is False


# API-N03
def test_mot_de_passe_jamais_renvoye_et_hache(api):
    reponse = api.post(INSCRIPTION, VALIDE, format='json')

    assert 'password' not in reponse.json()
    assert User.objects.get().password != MDP


# API-N04 à N08 : échecs attendus
@pytest.mark.parametrize(
    ('modification', 'champ'),
    [
        pytest.param({'email': 'pas-un-email'}, 'email', id='email-invalide'),
        pytest.param({'email': ''}, 'email', id='email-vide'),
        pytest.param({'password': '123'}, 'password', id='mdp-court'),
        pytest.param({'password': 'password'}, 'password', id='mdp-courant'),
        pytest.param({'first_name': ''}, 'first_name', id='prenom-vide'),
    ],
)
def test_inscription_invalide_400(api, modification, champ):
    reponse = api.post(INSCRIPTION, {**VALIDE, **modification}, format='json')

    assert reponse.status_code == 400
    assert champ in reponse.json()
    assert User.objects.count() == 0


# API-N09 : échec attendu
def test_email_deja_utilise_meme_en_majuscules(api):
    api.post(INSCRIPTION, VALIDE, format='json')

    reponse = api.post(INSCRIPTION, {**VALIDE, 'email': 'SARA@exemple.tn'}, format='json')

    assert reponse.status_code == 400
    assert User.objects.count() == 1


# API-N10
def test_connexion_valide_sans_tenir_compte_de_la_casse(api):
    User.objects.create_user('sara@exemple.tn', MDP)

    reponse = api.post(CONNEXION, {'email': 'SARA@Exemple.tn', 'password': MDP}, format='json')

    assert reponse.status_code == 200
    assert moi(reponse.json()['access']).status_code == 200


# API-N11 : échec attendu
def test_mauvais_mot_de_passe_401(api):
    User.objects.create_user('sara@exemple.tn', MDP)

    reponse = api.post(CONNEXION, {'email': 'sara@exemple.tn', 'password': 'faux'}, format='json')

    assert reponse.status_code == 401


# API-N12 : échec attendu
def test_compte_desactive_ne_se_connecte_pas(api):
    User.objects.create_user('sara@exemple.tn', MDP, is_active=False)

    reponse = api.post(CONNEXION, {'email': 'sara@exemple.tn', 'password': MDP}, format='json')

    assert reponse.status_code == 401


# API-N13
def test_refresh_lit_le_cookie(api):
    api.post(INSCRIPTION, VALIDE, format='json')

    reponse = api.post(RAFRAICHIR)

    assert reponse.status_code == 200
    assert moi(reponse.json()['access']).status_code == 200


# API-N13b : sécurité
@pytest.mark.parametrize('url', [INSCRIPTION, CONNEXION])
def test_refresh_uniquement_dans_un_cookie_protege(api, url):
    User.objects.create_user('autre@exemple.tn', MDP)
    donnees = VALIDE if url == INSCRIPTION else {'email': 'autre@exemple.tn', 'password': MDP}

    reponse = api.post(url, donnees, format='json')

    cookie = reponse.cookies[COOKIE_REFRESH]
    assert 'refresh' not in reponse.json()
    assert cookie['httponly'] is True
    assert cookie['samesite'] == 'Strict'
    assert cookie['path'] == '/api/auth/'
    assert cookie['secure'] is True


# API-N13c : valeur limite de configuration (développement local en HTTP)
def test_cookie_non_secure_seulement_en_debug(api, settings):
    settings.DEBUG = True

    reponse = api.post(INSCRIPTION, VALIDE, format='json')

    assert not reponse.cookies[COOKIE_REFRESH]['secure']


# API-N13d : échec attendu
def test_refresh_sans_cookie_401(api):
    assert api.post(RAFRAICHIR).status_code == 401


# API-N13e : échec attendu
def test_refresh_ignore_le_corps_de_la_requete(api):
    jeton = api.post(INSCRIPTION, VALIDE, format='json').cookies[COOKIE_REFRESH].value

    reponse = APIClient().post(RAFRAICHIR, {'refresh': jeton}, format='json')

    assert reponse.status_code == 401


# API-N13f : échec attendu
def test_cookie_falsifie_401(api):
    api.cookies[COOKIE_REFRESH] = 'faux-jeton'

    assert api.post(RAFRAICHIR).status_code == 401


# API-N13g
def test_deconnexion_supprime_le_cookie(api):
    api.post(INSCRIPTION, VALIDE, format='json')

    reponse = api.post(DECONNEXION)

    assert reponse.status_code == 204
    assert reponse.cookies[COOKIE_REFRESH].value == ''
    assert api.post(RAFRAICHIR).status_code == 401


# API-N14 : échec attendu
def test_jeton_falsifie_401(api):
    jeton = api.post(INSCRIPTION, VALIDE, format='json').json()['access']

    assert moi(f'{jeton[:-2]}xx').status_code == 401


# API-N15 : sécurité (force brute)
def test_trop_de_tentatives_429(api, monkeypatch):
    monkeypatch.setattr(ScopedRateThrottle, 'THROTTLE_RATES', {'auth': '2/min'})
    donnees = {'email': 'sara@exemple.tn', 'password': 'faux'}

    codes = [api.post(CONNEXION, donnees, format='json').status_code for _ in range(3)]

    assert codes == [401, 401, 429]


# API-N20 : Argon2id d'abord ; un ancien hachage PBKDF2 marche encore et se convertit à la connexion
def test_mot_de_passe_converti_en_argon2(api, settings):
    from django.contrib.auth.hashers import make_password

    settings.PASSWORD_HASHERS = [
        'django.contrib.auth.hashers.Argon2PasswordHasher',
        'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    ]
    ancien = User.objects.create(email='ancien@exemple.tn', role=Role.PATIENT)
    User.objects.filter(pk=ancien.pk).update(password=make_password(MDP, hasher='pbkdf2_sha256'))

    reponse = api.post(CONNEXION, {'email': 'ancien@exemple.tn', 'password': MDP}, format='json')

    assert reponse.status_code == 200
    ancien.refresh_from_db()
    assert ancien.password.startswith('argon2$argon2id$')
