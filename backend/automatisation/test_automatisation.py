import hashlib
import hmac
import json
from datetime import timedelta

import pytest
import requests
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import Role, User
from analyses import inference, services
from analyses.conftest import CERTAIN, MDP
from analyses.models import Analyse, StatutAnalyse
from automatisation import evenements
from automatisation import services as automatisation_services
from automatisation.models import Notification

pytestmark = pytest.mark.django_db

SECRET = 'secret-de-test-n8n'
API = '/api/automatisation'
# Bénin et certain (au-dessus du seuil de 0,6 des tests) : ni maligne ni incertaine.
NAEVUS = {'nv': 0.8, 'bcc': 0.04, 'akiec': 0.04, 'bkl': 0.04, 'df': 0.04, 'mel': 0.02, 'vasc': 0.02}


@pytest.fixture(autouse=True)
def automatisation(settings):
    settings.AUTOMATISATION_SECRET = SECRET
    settings.N8N_WEBHOOK_URL = 'http://n8n.test/webhook/skinlens'
    settings.URL_FRONTEND = 'http://app.test'


@pytest.fixture
def envoyes(monkeypatch):
    """Les événements partent tout de suite et sont gardés au lieu d'aller sur le réseau."""
    recus = []
    monkeypatch.setattr(evenements, 'lancer', lambda fonction, *args: fonction(*args))
    monkeypatch.setattr(
        evenements, 'poster', lambda corps, signature: recus.append((corps, signature))
    )
    return recus


@pytest.fixture
def n8n():
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {SECRET}')
    return client


def vieillir(analyse, **duree):
    Analyse.objects.filter(pk=analyse.pk).update(cree_le=timezone.now() - timedelta(**duree))


# INT-N01 : l'analyse terminée part à n8n dans un événement signé, puis va au praticien
# le moins chargé ; une lésion maligne lui est signalée en priorité
@pytest.mark.integration
def test_evenement_signe_puis_affectation_prioritaire(
    praticien, nouvelle_analyse, n8n, envoyes, django_capture_on_commit_callbacks
):
    with django_capture_on_commit_callbacks(execute=True):
        analyse = nouvelle_analyse(CERTAIN)

    corps, signature = envoyes[0]
    assert signature == hmac.new(SECRET.encode(), corps, hashlib.sha256).hexdigest()
    assert json.loads(corps) == {'evenement': 'analyse.analysee', 'analyse': str(analyse.pk)}

    message = n8n.post(f'{API}/analyses/{analyse.pk}/affecter/').json()
    assert message['prioritaire'] is True
    assert message['destinataires'] == [praticien.email]
    assert message['lien'] == f'http://app.test/espace/revue/{analyse.pk}'
    assert 'Mélanome' in message['texte'] and 'vous est confiée' in message['texte']
    analyse.refresh_from_db()
    assert analyse.praticien == praticien


# INT-N02 : affectation au praticien le moins chargé ; une analyse bénigne et sûre n'est pas
# prioritaire (elle attend la file du jour)
@pytest.mark.integration
def test_affectation_au_moins_charge(praticien, nouvelle_analyse, n8n):
    occupe = User.objects.create_user('occupe@exemple.tn', MDP, role=Role.PRATICIEN)
    for _ in range(2):
        services.affecter(nouvelle_analyse(NAEVUS), occupe)
    services.affecter(nouvelle_analyse(NAEVUS), praticien)
    analyse = nouvelle_analyse(NAEVUS)

    message = n8n.post(f'{API}/analyses/{analyse.pk}/affecter/').json()

    assert message['destinataires'] == [praticien.email]  # 1 en attente contre 2
    assert message['prioritaire'] is False


# INT-N11 : avec l'orchestration, l'envoi rend la main tout de suite et n8n pilote la suite
@pytest.mark.integration
def test_upload_orchestre_par_n8n(
    settings,
    patient,
    lesion,
    image,
    client_de,
    n8n,
    envoyes,
    monkeypatch,
    django_capture_on_commit_callbacks,
):
    settings.ORCHESTRATION_N8N = True
    services.donner_consentement(patient)
    with django_capture_on_commit_callbacks(execute=True):
        reponse = client_de(patient).post(
            f'/api/lesions/{lesion.pk}/analyses/', {'image': image(), 'type_image': 'smartphone'}
        )
    assert reponse.status_code == 201 and reponse.json()['statut'] == 'soumise'
    assert json.loads(envoyes[0][0]) == {
        'evenement': 'analyse.soumise',
        'analyse': reponse.json()['id'],
    }

    monkeypatch.setattr(inference, 'predire', lambda *_: inference.Prediction('v2', NAEVUS, None))
    assert n8n.post(f'{API}/analyses/{reponse.json()["id"]}/analyser/').status_code == 200
    assert Analyse.objects.get(pk=reponse.json()['id']).statut == StatutAnalyse.ANALYSEE


# INT-N12 : une image que le modèle ne reconnaît pas reste dans le parcours, signalée au praticien
@pytest.mark.integration
def test_image_atypique_gardee(patient, nouvelle_analyse, n8n, monkeypatch):
    faite = nouvelle_analyse(NAEVUS)
    soumise = Analyse.objects.create(
        lesion=faite.lesion,
        consentement=faite.consentement,
        image=faite.image,
        type_image='smartphone',
    )
    hors = inference.Prediction('v2', NAEVUS, None, hors_domaine=True)
    monkeypatch.setattr(inference, 'predire', lambda *_: hors)

    reponse = n8n.post(f'{API}/analyses/{soumise.pk}/analyser/')

    assert reponse.status_code == 200
    soumise.refresh_from_db()
    assert soumise.image_atypique and soumise.est_incertaine


# INT-N03 : RGPD, le patient est prévenu de l'avis sans que le diagnostic quitte la plateforme
@pytest.mark.integration
def test_avis_disponible_sans_diagnostic(
    praticien, patient, nouvelle_analyse, envoyes, django_capture_on_commit_callbacks
):
    analyse = nouvelle_analyse(CERTAIN)
    envoyes.clear()
    with django_capture_on_commit_callbacks(execute=True):
        services.valider(analyse, praticien, analyse.classe_predite, 'Exérèse conseillée.')

    evenement = json.loads(envoyes[0][0])
    assert evenement['evenement'] == 'analyse.validee'
    assert evenement['destinataires'] == [patient.email]
    assert 'Mélanome' not in evenement['texte'] and 'Exérèse' not in evenement['texte']


# INT-N04 : sans adresse n8n rien ne part, et n8n en panne ne fait jamais échouer l'analyse
@pytest.mark.integration
def test_n8n_absent_ou_en_panne(
    settings, nouvelle_analyse, monkeypatch, django_capture_on_commit_callbacks
):
    def panne(*args, **kwargs):
        raise requests.ConnectionError('n8n arrêté')

    monkeypatch.setattr(evenements.requests, 'post', panne)
    monkeypatch.setattr(evenements, 'lancer', lambda fonction, *args: fonction(*args))
    with django_capture_on_commit_callbacks(execute=True):
        assert nouvelle_analyse(CERTAIN).statut == StatutAnalyse.ANALYSEE

    settings.N8N_WEBHOOK_URL = ''
    with django_capture_on_commit_callbacks() as rappels:
        nouvelle_analyse(CERTAIN)
    assert rappels == []


# API-N05 : l'API d'automatisation n'accepte que le jeton de n8n, et rien sans secret configuré
@pytest.mark.api
def test_jeton_obligatoire(settings, patient, client_de):
    url = f'{API}/a-faire/rappel_24h/'
    assert APIClient().get(url).status_code == 403
    faux = APIClient()
    faux.credentials(HTTP_AUTHORIZATION='Bearer pas-le-bon')
    assert faux.get(url).status_code == 403
    assert client_de(patient).get(url).status_code == 403  # un compte, même connecté, ne suffit pas
    settings.AUTOMATISATION_SECRET = ''
    vide = APIClient()
    vide.credentials(HTTP_AUTHORIZATION='Bearer ')
    assert vide.get(url).status_code == 403


# API-N06 : rappel à 24 h, puis plus rien une fois le message réservé (jamais deux fois)
@pytest.mark.api
def test_rappel_24h_une_seule_fois(n8n, praticien, nouvelle_analyse):
    recente, ancienne = nouvelle_analyse(NAEVUS), nouvelle_analyse(NAEVUS)
    vieillir(ancienne, hours=25)

    elements = n8n.get(f'{API}/a-faire/rappel_24h/').json()['elements']
    assert [e['cle'] for e in elements] == [str(ancienne.pk)]
    assert str(recente.pk) not in [e['cle'] for e in elements]
    reservation = {k: elements[0][k] for k in ('type', 'cle', 'destinataires', 'sujet')}
    assert n8n.post(f'{API}/notifications/', reservation, format='json').status_code == 201
    assert n8n.post(f'{API}/notifications/', reservation, format='json').status_code == 409
    assert n8n.get(f'{API}/a-faire/rappel_24h/').json()['elements'] == []
    assert Notification.objects.count() == 1


# API-N07 : escalade à l'administrateur après 48 h, et analyse bloquée à relancer
@pytest.mark.api
def test_escalades_et_relances(n8n, praticien, admin, patient, nouvelle_analyse):
    attente = nouvelle_analyse(NAEVUS)
    vieillir(attente, hours=50)
    bloquee = Analyse.objects.create(
        lesion=attente.lesion,
        consentement=attente.consentement,
        image=attente.image,
        type_image='smartphone',
    )
    vieillir(bloquee, minutes=15)

    def cles(type_):
        reponse = n8n.get(f'{API}/a-faire/{type_}/').json()['elements']
        return {e['cle']: e['destinataires'] for e in reponse}

    assert cles('escalade_48h') == {str(attente.pk): [admin.email]}
    assert cles('bloquee') == {str(bloquee.pk): [admin.email]}
    for retire in ('non_lue_3j', 'suivi_30j', 'file_du_jour', 'rapport_hebdo'):
        assert n8n.get(f'{API}/a-faire/{retire}/').status_code == 404


# API-N08 : la dérive du modèle (accord sous 80 % sur au moins 10 avis) remonte à Prometheus
@pytest.mark.api
def test_derive_du_modele(praticien, nouvelle_analyse):
    nv = services.ClasseLesion.objects.get(code='nv')
    for _ in range(10):  # 10 avis qui corrigent tous le modèle
        analyse = nouvelle_analyse(CERTAIN)
        services.valider(analyse, praticien, nv, '')

    assert automatisation_services.mesures_semaine(timezone.now())['derive'] is True


# API-N09 : relance d'une analyse bloquée, avec un code qui dit à n8n quoi faire ensuite
@pytest.mark.api
def test_relance_par_n8n(n8n, nouvelle_analyse, monkeypatch):
    faite = nouvelle_analyse(NAEVUS)
    bloquee = Analyse.objects.create(
        lesion=faite.lesion,
        consentement=faite.consentement,
        image=faite.image,
        type_image='smartphone',
    )
    url = f'{API}/analyses/{bloquee.pk}/analyser/'

    def panne(*args):
        raise inference.MoteurIndisponible

    monkeypatch.setattr(inference, 'predire', panne)
    assert n8n.post(url).status_code == 503
    monkeypatch.setattr(inference, 'predire', lambda *_: inference.Prediction('v2', NAEVUS, None))
    assert n8n.post(url).status_code == 200
    assert n8n.post(url).status_code == 409  # déjà analysée
    assert n8n.get(f'{API}/a-faire/inconnu/').status_code == 404


# API-N10 : sans praticien actif, aucun message sans destinataire n'est proposé
@pytest.mark.api
def test_pas_de_message_sans_destinataire(n8n, nouvelle_analyse):
    vieillir(nouvelle_analyse(NAEVUS), hours=30)
    User.objects.create_user('ancien@exemple.tn', MDP, role=Role.PRATICIEN, is_active=False)

    assert n8n.get(f'{API}/a-faire/rappel_24h/').json()['elements'] == []


# API-N13 : le workflow planifié lit une seule liste (rappels, escalades, messages non lus) ;
# l'escalade à 48 h donne à l'admin les praticiens les moins chargés, sans le praticien actuel
@pytest.mark.api
def test_messages_planifies_et_escalade(n8n, praticien, admin, nouvelle_analyse):
    User.objects.create_user(
        'collegue@exemple.tn', MDP, role=Role.PRATICIEN, first_name='Ines', last_name='Haddad'
    )
    en_retard, en_attente = nouvelle_analyse(NAEVUS), nouvelle_analyse(NAEVUS)
    services.affecter(en_retard, praticien)
    vieillir(en_retard, hours=50)
    vieillir(en_attente, hours=25)

    elements = n8n.get(f'{API}/a-faire/').json()['elements']

    assert [e['type'] for e in elements] == ['rappel_24h', 'rappel_24h', 'escalade_48h']
    assert {e['cle'] for e in elements[:2]} == {str(en_retard.pk), str(en_attente.pk)}
    escalade = elements[2]
    assert escalade['cle'] == str(en_retard.pk)
    assert escalade['destinataires'] == [admin.email]
    assert 'Dr Ines Haddad (0 en attente)' in escalade['texte']
    assert 'dr@exemple.tn' not in escalade['texte'].split('à contacter')[1]  # pas l'actuel
    assert 'http' not in escalade['texte']  # plus de lien de décision dans l'e-mail
