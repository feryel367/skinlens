import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from accounts.models import Role
from accounts.views import COOKIE_REFRESH

User = get_user_model()
pytestmark = [pytest.mark.api, pytest.mark.django_db]

COMPTES = '/api/comptes/'
MDP = 'Lentille-derme-42'
PRATICIEN = {
    'email': 'dr.ali@exemple.tn',
    'password': MDP,
    'first_name': 'Amine',
    'last_name': 'Ali',
    'specialite': 'Dermatologie',
}


@pytest.fixture(autouse=True)
def vider_le_compteur_de_requetes():
    cache.clear()


@pytest.fixture
def admin():
    return User.objects.create_superuser('admin@exemple.tn', MDP)


@pytest.fixture
def patient():
    return User.objects.create_user('sara@exemple.tn', MDP, first_name='Sara')


def client_de(utilisateur):
    client = APIClient()
    client.force_authenticate(utilisateur)
    return client


def detail(utilisateur):
    return f'{COMPTES}{utilisateur.pk}/'


# API-C01
def test_admin_liste_les_comptes(admin, patient):
    reponse = client_de(admin).get(COMPTES)

    assert reponse.status_code == 200
    assert reponse.json()['count'] == 2


# API-C02 : sécurité
@pytest.mark.parametrize('role', [Role.PATIENT, Role.PRATICIEN])
def test_les_autres_roles_sont_refuses(role):
    utilisateur = User.objects.create_user('autre@exemple.tn', MDP, role=role)

    client = client_de(utilisateur)

    assert client.get(COMPTES).status_code == 403
    assert client.post(COMPTES, PRATICIEN, format='json').status_code == 403
    assert client.patch(detail(utilisateur), {'is_active': False}).status_code == 403


# API-C03 : sécurité
def test_liste_refusee_sans_compte():
    assert APIClient().get(COMPTES).status_code == 401


# API-C04
def test_recherche_par_nom(admin, patient):
    resultats = client_de(admin).get(COMPTES, {'search': 'sara'}).json()['results']

    assert [compte['email'] for compte in resultats] == ['sara@exemple.tn']


# API-C05
def test_filtre_par_role(admin, patient):
    resultats = client_de(admin).get(COMPTES, {'role': Role.ADMIN}).json()['results']

    assert [compte['email'] for compte in resultats] == ['admin@exemple.tn']


# API-C06
def test_admin_cree_un_praticien(admin):
    reponse = client_de(admin).post(COMPTES, PRATICIEN, format='json')

    assert reponse.status_code == 201
    assert reponse.json()['role'] == Role.PRATICIEN
    assert 'password' not in reponse.json()
    assert User.objects.get(email=PRATICIEN['email']).check_password(MDP)


# API-C07 : sécurité
def test_le_role_envoye_est_ignore(admin):
    client_de(admin).post(COMPTES, {**PRATICIEN, 'role': Role.ADMIN}, format='json')

    assert User.objects.get(email=PRATICIEN['email']).role == Role.PRATICIEN


# API-C08
def test_praticien_sans_specialite_refuse(admin):
    sans = {cle: valeur for cle, valeur in PRATICIEN.items() if cle != 'specialite'}

    reponse = client_de(admin).post(COMPTES, sans, format='json')

    assert reponse.status_code == 400
    assert 'specialite' in reponse.json()


# API-C09
def test_mot_de_passe_faible_refuse(admin):
    reponse = client_de(admin).post(COMPTES, {**PRATICIEN, 'password': '123'}, format='json')

    assert reponse.status_code == 400
    assert 'password' in reponse.json()


# API-C10
def test_email_deja_pris_refuse(admin, patient):
    reponse = client_de(admin).post(COMPTES, {**PRATICIEN, 'email': patient.email}, format='json')

    assert reponse.status_code == 400
    assert 'email' in reponse.json()


# API-C11 : sécurité
def test_compte_desactive_ne_peut_plus_rien_faire(admin, patient):
    api = APIClient()
    connexion = api.post(
        '/api/auth/connexion/', {'email': patient.email, 'password': MDP}, format='json'
    )
    jeton = connexion.json()['access']
    refresh = api.cookies[COOKIE_REFRESH].value

    reponse = client_de(admin).patch(detail(patient), {'is_active': False}, format='json')

    assert reponse.status_code == 200
    assert reponse.json()['is_active'] is False
    assert (
        APIClient().get('/api/moi/', headers={'Authorization': f'Bearer {jeton}'}).status_code
        == 401
    )
    nouveau = APIClient()
    nouveau.cookies[COOKIE_REFRESH] = refresh
    assert nouveau.post('/api/auth/rafraichir/').status_code == 401
    assert (
        APIClient()
        .post('/api/auth/connexion/', {'email': patient.email, 'password': MDP}, format='json')
        .status_code
        == 401
    )


# API-C12
def test_compte_reactive_peut_se_reconnecter(admin, patient):
    client = client_de(admin)
    client.patch(detail(patient), {'is_active': False}, format='json')

    client.patch(detail(patient), {'is_active': True}, format='json')

    assert (
        APIClient()
        .post('/api/auth/connexion/', {'email': patient.email, 'password': MDP}, format='json')
        .status_code
        == 200
    )


# API-C13
def test_admin_ne_peut_pas_se_desactiver(admin):
    reponse = client_de(admin).patch(detail(admin), {'is_active': False}, format='json')

    assert reponse.status_code == 400
    admin.refresh_from_db()
    assert admin.is_active is True


# API-C14 : sécurité
def test_patch_ne_change_que_l_etat_actif(admin, patient):
    client_de(admin).patch(
        detail(patient), {'role': Role.ADMIN, 'email': 'pirate@exemple.tn'}, format='json'
    )

    patient.refresh_from_db()
    assert patient.role == Role.PATIENT
    assert patient.email == 'sara@exemple.tn'
