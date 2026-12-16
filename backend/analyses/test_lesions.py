from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from analyses.models import Lesion

pytestmark = [pytest.mark.api, pytest.mark.django_db]

LESIONS = '/api/lesions/'
VALIDE = {'localisation': 'bras', 'description': 'Grain de beauté', 'date_apparition': '2025-03-01'}


def detail(lesion):
    return f'{LESIONS}{lesion.pk}/'


# API-L01
def test_patient_cree_une_lesion(patient, client_de):
    reponse = client_de(patient).post(LESIONS, VALIDE, format='json')

    assert reponse.status_code == 201
    assert reponse.json()['nombre_analyses'] == 0
    assert Lesion.objects.get().patient == patient


# API-L02 : sécurité
def test_le_patient_envoye_est_ignore(patient, autre_patient, client_de):
    client_de(patient).post(LESIONS, {**VALIDE, 'patient': autre_patient.pk}, format='json')

    assert Lesion.objects.get().patient == patient


# API-L03
def test_localisation_inconnue_refusee(patient, client_de):
    reponse = client_de(patient).post(LESIONS, {'localisation': 'lune'}, format='json')

    assert reponse.status_code == 400
    assert 'localisation' in reponse.json()


# API-L04 : valeur limite
def test_date_future_refusee(patient, client_de):
    demain = timezone.localdate() + timedelta(days=1)

    reponse = client_de(patient).post(
        LESIONS, {'localisation': 'bras', 'date_apparition': demain}, format='json'
    )

    assert reponse.status_code == 400
    assert 'date_apparition' in reponse.json()


# API-L05
def test_date_inconnue_acceptee(patient, client_de):
    reponse = client_de(patient).post(
        LESIONS, {'localisation': 'bras', 'date_apparition': None}, format='json'
    )

    assert reponse.status_code == 201


# API-L06 : RM5
def test_liste_limitee_a_mes_lesions(patient, autre_patient, lesion, client_de):
    Lesion.objects.create(patient=autre_patient, localisation='pied')

    resultats = client_de(patient).get(LESIONS).json()['results']

    assert [element['id'] for element in resultats] == [str(lesion.pk)]


# API-L07
def test_modification(patient, lesion, client_de):
    reponse = client_de(patient).patch(detail(lesion), {'localisation': 'main'}, format='json')

    assert reponse.status_code == 200
    lesion.refresh_from_db()
    assert lesion.localisation == 'main'


# API-L08
def test_suppression(patient, lesion, client_de):
    assert client_de(patient).delete(detail(lesion)).status_code == 204
    assert not Lesion.objects.exists()


# API-L09 : RM5
@pytest.mark.parametrize('methode', ['get', 'patch', 'delete'])
def test_lesion_d_un_autre_invisible(methode, autre_patient, lesion, client_de):
    client = client_de(autre_patient)

    reponse = getattr(client, methode)(detail(lesion), {'localisation': 'main'}, format='json')

    assert reponse.status_code == 404
    lesion.refresh_from_db()
    assert lesion.localisation == 'dos'


# API-L10 : sécurité
def test_refus_sans_compte():
    assert APIClient().get(LESIONS).status_code == 401


# API-L11 : sécurité
def test_refus_pour_un_praticien(praticien, client_de):
    assert client_de(praticien).get(LESIONS).status_code == 403


# PERF-L01 : pas de requête N+1
def test_liste_en_nombre_de_requetes_constant(patient, client_de, django_assert_num_queries):
    Lesion.objects.bulk_create(Lesion(patient=patient, localisation='dos') for _ in range(15))
    client = client_de(patient)

    with django_assert_num_queries(2):  # COUNT de pagination + page de résultats
        reponse = client.get(LESIONS)

    assert len(reponse.json()['results']) == 15
