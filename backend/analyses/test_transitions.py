"""Tests boîte noire (TD2) : transitions d'états d'une analyse et table de décision de l'envoi.

L'oracle est la spécification (diagramme d'états et règles RM1 à RM5), jamais le code.
"""

from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image as ImagePil
from rest_framework.test import APIClient

from analyses import services
from analyses.conftest import CERTAIN
from analyses.models import Analyse, ClasseLesion, StatutAnalyse

pytestmark = [pytest.mark.api, pytest.mark.django_db]

SOUMISE, ANALYSEE, VALIDEE, CLOTUREE = (
    StatutAnalyse.SOUMISE,
    StatutAnalyse.ANALYSEE,
    StatutAnalyse.VALIDEE,
    StatutAnalyse.CLOTUREE,
)
SUPPRIMEE = 'supprimée'


@pytest.fixture
def analyse_au_statut(nouvelle_analyse, praticien):
    """Amène une analyse dans l'état voulu par le chemin normal de l'application."""

    def amener(statut):
        analyse = nouvelle_analyse(CERTAIN)
        if statut == SOUMISE:
            Analyse.objects.filter(pk=analyse.pk).update(statut=SOUMISE)
            analyse.probabilites.all().delete()
        if statut in (VALIDEE, CLOTUREE):
            services.valider(analyse, praticien, ClasseLesion.objects.get(code='mel'), '')
        if statut == CLOTUREE:
            services.prendre_connaissance(analyse)
        return analyse

    return amener


def evenement(nom, analyse, clients):
    patient, praticien = clients
    url = f'/api/analyses/{analyse.pk}/'
    if nom == 'relancer':
        return patient.post(f'{url}relancer/')
    if nom == 'valider':
        return praticien.post(
            f'/api/revue/analyses/{analyse.pk}/validation/', {'classe': 'mel', 'commentaire': ''}
        )
    if nom == 'lire':
        return patient.post(f'{url}lecture/')
    if nom == 'supprimer':
        return patient.delete(url)
    return patient.get(f'{url}pdf/')  # exporter


# Table complète états × événements : chaque case est un test (TD2, exercice 3).
TRANSITIONS = [
    # (état de départ, événement, code HTTP attendu, état d'arrivée)
    (SOUMISE, 'relancer', 200, ANALYSEE),
    (SOUMISE, 'valider', 409, SOUMISE),
    (SOUMISE, 'lire', 409, SOUMISE),
    (SOUMISE, 'supprimer', 204, SUPPRIMEE),
    (SOUMISE, 'exporter', 409, SOUMISE),
    (ANALYSEE, 'relancer', 409, ANALYSEE),
    (ANALYSEE, 'valider', 201, VALIDEE),
    (ANALYSEE, 'lire', 409, ANALYSEE),
    (ANALYSEE, 'supprimer', 204, SUPPRIMEE),
    (ANALYSEE, 'exporter', 409, ANALYSEE),
    (VALIDEE, 'relancer', 409, VALIDEE),
    (VALIDEE, 'valider', 409, VALIDEE),  # RM4 : une seule validation
    (VALIDEE, 'lire', 200, CLOTUREE),
    (VALIDEE, 'supprimer', 409, VALIDEE),
    (VALIDEE, 'exporter', 200, VALIDEE),
    (CLOTUREE, 'relancer', 409, CLOTUREE),
    (CLOTUREE, 'valider', 409, CLOTUREE),  # RM4 : clôturée = figée
    (CLOTUREE, 'lire', 200, CLOTUREE),  # relire n'est pas une erreur
    (CLOTUREE, 'supprimer', 409, CLOTUREE),
    (CLOTUREE, 'exporter', 200, CLOTUREE),
]


# API-ET01 à API-ET20 : transitions autorisées et interdites
@pytest.mark.parametrize(
    ('depart', 'nom', 'code', 'arrivee'),
    TRANSITIONS,
    ids=[f'ET{i:02d}-{d}-{n}' for i, (d, n, _, _) in enumerate(TRANSITIONS, 1)],
)
def test_transition(depart, nom, code, arrivee, analyse_au_statut, client_de, patient, praticien):
    analyse = analyse_au_statut(depart)

    reponse = evenement(nom, analyse, (client_de(patient), client_de(praticien)))

    assert reponse.status_code == code
    etat = Analyse.objects.filter(pk=analyse.pk).values_list('statut', flat=True).first()
    assert (etat or SUPPRIMEE) == arrivee


# API-ET21 : un scénario qui passe par toutes les transitions valides jusqu'à la clôture
def test_scenario_complet(analyse_au_statut, client_de, patient, praticien):
    analyse = analyse_au_statut(SOUMISE)
    clients = (client_de(patient), client_de(praticien))

    for nom in ('relancer', 'valider', 'exporter', 'lire'):
        assert evenement(nom, analyse, clients).status_code < 300
    assert Analyse.objects.get(pk=analyse.pk).statut == CLOTUREE


# Table de décision simplifiée de POST /lesions/{id}/analyses/ (TD2, exercice 2) :
# les contrôles s'enchaînent, la première condition fausse décide du résultat.
DECISIONS = [
    # (jeton, rôle patient, fichier valide, consentement, image nette, code attendu)
    (False, None, None, None, None, 401),
    (True, False, None, None, None, 403),
    (True, True, False, None, None, 400),
    (True, True, True, None, False, 400),  # RM3 : refusée avant le stockage
    (True, True, True, False, True, 403),  # RM1
    (True, True, True, True, True, 201),
]


# API-DT01 à API-DT06 : une colonne de la table = un test
@pytest.mark.parametrize(
    ('jeton', 'est_patient', 'valide', 'consentement', 'nette', 'code'),
    DECISIONS,
    ids=[f'DT{i:02d}' for i in range(1, len(DECISIONS) + 1)],
)
def test_decision_envoi(
    jeton, est_patient, valide, consentement, nette, code, patient, praticien, lesion, image
):
    client = APIClient()
    if jeton:
        client.force_authenticate(patient if est_patient else praticien)
    if consentement:
        services.donner_consentement(patient)
    if valide is False:
        fichier = SimpleUploadedFile('faux.jpg', b'pas une image')
    elif nette is False:
        tampon = BytesIO()
        ImagePil.new('RGB', (400, 400), 'black').save(tampon, 'JPEG')
        fichier = SimpleUploadedFile('noire.jpg', tampon.getvalue())
    else:
        fichier = image()

    reponse = client.post(
        f'/api/lesions/{lesion.pk}/analyses/',
        {'image': fichier, 'type_image': 'smartphone'},
        format='multipart',
    )

    assert reponse.status_code == code
    assert Analyse.objects.exists() is (code == 201)
