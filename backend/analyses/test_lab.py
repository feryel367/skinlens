import json
from io import BytesIO
from pathlib import Path

import pytest
from django.core.management import CommandError, call_command
from PIL import Image

from analyses import inference, services
from analyses.conftest import CERTAIN, DOUTEUX
from analyses.models import Analyse, VersionModele
from audit.models import Action, Trace

pytestmark = [pytest.mark.api, pytest.mark.django_db]


@pytest.fixture
def dr(praticien, client_de):
    return client_de(praticien)


def url(analyse, suite=''):
    return f'/api/revue/analyses/{analyse.pk}/{suite}'


# API-LAB01 : mesures RM3 et durée d'inférence gardées pour le Lab
def test_lab_complet(dr, patient, client_de, lesion, image):
    services.donner_consentement(patient)
    reponse = client_de(patient).post(
        f'/api/lesions/{lesion.pk}/analyses/',
        {'image': image(taille=(400, 300)), 'type_image': 'smartphone'},
        format='multipart',
    )
    analyse = Analyse.objects.get(pk=reponse.json()['id'])

    corps = dr.get(url(analyse, 'lab/')).json()

    assert corps['qualite']['nettete'] > corps['qualite']['nettete_min']
    assert corps['qualite']['luminosite'] is not None
    assert corps['inference']['duree_ms'] is not None
    assert corps['pretraitement']['origine'] == [400, 300]
    assert len(corps['pretraitement']['histogramme']['r']) == 32
    valeurs = [s['valeur'] for s in corps['scores']]
    assert valeurs == sorted(valeurs, reverse=True) and len(valeurs) == 7
    assert 0 <= corps['entropie'] <= 1
    assert corps['marge'] == pytest.approx(valeurs[0] - valeurs[1])


# API-LAB02 : l'image prétraitée est en 224 x 224, et sa consultation est tracée
def test_vue_du_modele(dr, praticien, nouvelle_analyse):
    analyse = nouvelle_analyse()

    reponse = dr.get(url(analyse, 'vue-modele/'))

    assert Image.open(BytesIO(reponse.content)).size == (224, 224)
    assert Trace.objects.filter(utilisateur=praticien, action=Action.CONSULTATION).exists()


# API-LAB03 : les activations n'existent qu'avec un vrai modèle
def test_activations(dr, nouvelle_analyse, monkeypatch, lesion, patient, image):
    assert dr.get(url(nouvelle_analyse(), 'activations/')).status_code == 404

    mosaique = BytesIO()
    Image.new('RGB', (64, 32)).save(mosaique, 'PNG')
    prediction = inference.Prediction('v1', CERTAIN, None, mosaique.getvalue())
    monkeypatch.setattr(inference, 'predire', lambda *_: prediction)
    analyse = Analyse.objects.create(
        lesion=lesion,
        consentement=services.donner_consentement(patient),
        image=image(),
        type_image='smartphone',
    )
    services.analyser(analyse)

    assert dr.get(url(analyse, 'activations/')).status_code == 200
    assert dr.get(url(analyse, 'lab/')).json()['a_activations'] is True


# API-LAB04 : le Lab montre l'image : réservé au praticien
def test_lab_interdit_au_patient(client_de, patient, nouvelle_analyse):
    assert client_de(patient).get(url(nouvelle_analyse(), 'lab/')).status_code == 403


def ecrire_artefacts(dossier, version='efficientnet-v1', version_rapport=None):
    (dossier / 'meta.json').write_text(json.dumps({'version': version, 'temperature': 1.4}))
    rapport = {
        'version': version_rapport or version,
        'architecture': 'efficientnet_b0',
        'test': {'dermoscopique': {'balanced_accuracy': 0.7}},
    }
    (dossier / 'rapport.json').write_text(json.dumps(rapport))


# INT-M01 : l'historique des versions vient du rapport d'entraînement
def test_import_modele(tmp_path, client_de, admin, nouvelle_analyse):
    ecrire_artefacts(tmp_path)
    call_command('importer_modele', tmp_path, stdout=None)
    call_command('importer_modele', tmp_path, stdout=None)  # réimporter met à jour
    nouvelle_analyse()  # traitée par « efficientnet-v1 » (fixture)

    corps = client_de(admin).get('/api/modeles/').json()

    assert VersionModele.objects.count() == 1
    assert corps[0]['architecture'] == 'efficientnet_b0'
    assert corps[0]['metriques']['test']['dermoscopique']['balanced_accuracy'] == 0.7
    assert corps[0]['analyses'] == 1


# INT-M02 : deux fichiers de deux entraînements différents sont refusés
def test_import_modele_incoherent(tmp_path):
    ecrire_artefacts(tmp_path, version_rapport='autre')

    with pytest.raises(CommandError):
        call_command('importer_modele', tmp_path, stdout=None)


# API-M01 : le patient ne voit pas le centre d'évaluation
def test_modeles_interdits_au_patient(client_de, patient):
    assert client_de(patient).get('/api/modeles/').status_code == 403


# API-M02 : B11, l'administrateur met une version en service puis revient en arrière
def test_activation_et_retour_arriere(tmp_path, client_de, admin, praticien, nouvelle_analyse):
    for version in ('v1', 'v2'):
        dossier = tmp_path / version
        dossier.mkdir()
        ecrire_artefacts(dossier, version=version)
        call_command('importer_modele', dossier, stdout=None)
    client = client_de(admin)

    def active():
        return VersionModele.objects.get(active=True).version

    assert active() == 'v1'  # la première importée est mise en service
    assert client.post('/api/modeles/v2/activer/').status_code == 204
    assert active() == 'v2'
    client.post('/api/modeles/v1/activer/')  # retour arrière
    assert active() == 'v1'
    assert client.get('/api/modeles/').json()[0]['version'] == 'v1'  # la version active en tête
    assert client.post('/api/modeles/v9/activer/').status_code == 404
    assert client_de(praticien).post('/api/modeles/v2/activer/').status_code == 403


# API-M03 : la version en service est celle envoyée au moteur
def test_version_active_utilisee_pour_predire(tmp_path, monkeypatch, nouvelle_analyse):
    ecrire_artefacts(tmp_path, version='v7')
    call_command('importer_modele', tmp_path, stdout=None)
    premiere = nouvelle_analyse()
    versions = []

    def espion(contenu, type_image, version=None):
        versions.append(version)
        return inference.Prediction('v7', CERTAIN)

    monkeypatch.setattr(inference, 'predire', espion)
    analyse = Analyse.objects.create(
        lesion=premiere.lesion,
        consentement=premiere.consentement,
        image=premiere.image.name,
        type_image='smartphone',
    )

    services.analyser(analyse)

    assert versions == ['v7']


def png():
    tampon = BytesIO()
    Image.new('RGBA', (8, 8)).save(tampon, 'PNG')
    return tampon.getvalue()


# API-LAB05 : XAI, une carte par classe probable, servie au praticien, effacée avec l'analyse
def test_cartes_par_classe(dr, client_de, monkeypatch, lesion, patient, image):
    cartes = {'nv': png(), 'mel': png()}
    prediction = inference.Prediction('v1', CERTAIN, cartes=cartes)  # mel 0,9 puis nv
    monkeypatch.setattr(inference, 'predire', lambda *_: prediction)
    analyse = Analyse.objects.create(
        lesion=lesion,
        consentement=services.donner_consentement(patient),
        image=image(),
        type_image='smartphone',
    )
    services.analyser(analyse)

    assert dr.get(url(analyse, 'lab/')).json()['cartes_classes'] == ['mel', 'nv']  # par score
    assert dr.get(url(analyse, 'carte/?classe=nv')).status_code == 200
    assert dr.get(url(analyse, 'carte/?classe=bcc')).status_code == 404
    assert client_de(patient).get(url(analyse, 'carte/?classe=nv')).status_code == 403

    fichiers = [carte.image.path for carte in analyse.cartes_classes.all()]
    services.supprimer_analyse(analyse)
    assert not any(Path(f).exists() for f in fichiers)


# API-LAB06 : zone regardée par le modèle, montrée au patient si le résultat l'est (RM2)
@pytest.mark.parametrize(('probabilites', 'attendu'), [(CERTAIN, 200), (DOUTEUX, 404)])
def test_zone_analysee_patient(
    client_de, monkeypatch, lesion, patient, autre_patient, image, probabilites, attendu
):
    cartes = {'mel': png(), 'nv': png()}
    prediction = inference.Prediction('v1', probabilites, cartes=cartes)
    monkeypatch.setattr(inference, 'predire', lambda *_: prediction)
    analyse = Analyse.objects.create(
        lesion=lesion,
        consentement=services.donner_consentement(patient),
        image=image(),
        type_image='smartphone',
    )
    services.analyser(analyse)
    zone = f'/api/analyses/{analyse.pk}/zone/'

    assert client_de(patient).get(zone).status_code == attendu
    assert client_de(autre_patient).get(zone).status_code == 404
