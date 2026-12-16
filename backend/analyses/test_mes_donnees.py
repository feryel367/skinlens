import io
import json
import zipfile

import pytest
from django.core.files.storage import default_storage
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import User
from analyses import services
from analyses.conftest import CERTAIN
from analyses.models import Analyse, Consentement, Lesion
from audit.models import Action, Trace
from messagerie.models import Message

pytestmark = [pytest.mark.django_db, pytest.mark.api]


def ecrire(client, analyse, texte):
    return client.post(f'/api/analyses/{analyse.pk}/conversation/', {'texte': texte})


# API-RG10 : droit d'accès, le patient voit qui a consulté ses images, sans ses propres actions
def test_acces_aux_images(patient, praticien, client_de, nouvelle_analyse):
    analyse = nouvelle_analyse(CERTAIN)
    client_de(praticien).get(f'/api/analyses/{analyse.pk}/image/')
    client_de(patient).get(f'/api/analyses/{analyse.pk}/image/')

    resume = client_de(patient).get('/api/mes-donnees/').json()

    assert resume['analyses'] == 1
    assert resume['consentements'][0]['retire_le'] is None
    assert {a['qui'] for a in resume['acces']} == {
        f'Dr {praticien.get_full_name() or praticien.email}'
    }
    assert resume['acces'][0]['localisation'] == analyse.lesion.localisation


# API-RG11 : portabilité, une archive avec le JSON lisible et l'image originale
def test_export_zip(patient, praticien, client_de, nouvelle_analyse):
    analyse = nouvelle_analyse(CERTAIN)
    services.affecter(analyse, praticien)
    ecrire(client_de(patient), analyse, 'Est-ce grave ?')

    reponse = client_de(patient).get('/api/mes-donnees/export/')

    assert reponse.status_code == 200
    assert reponse['Content-Type'] == 'application/zip'
    archive = zipfile.ZipFile(io.BytesIO(reponse.content))
    donnees = json.loads(archive.read('donnees.json'))
    assert donnees['profil']['email'] == patient.email
    exportee = donnees['lesions'][0]['analyses'][0]
    assert exportee['messages'][0]['texte'] == 'Est-ce grave ?'
    assert 'avis_du_praticien' not in exportee  # pas encore validée : rien de plus que l'appli
    assert exportee['image'] in archive.namelist()


# API-RG12 : effacement, tout part sauf des traces anonymes ; l'adresse doit être retapée
def test_suppression_du_compte(
    patient,
    autre_patient,
    praticien,
    client_de,
    nouvelle_analyse,
    django_capture_on_commit_callbacks,
):
    analyse = nouvelle_analyse(CERTAIN)
    fichier = analyse.image.name
    jeton = AccessToken.for_user(patient)
    ecrire(client_de(patient), analyse, 'Bonjour')
    client = client_de(patient)

    assert client.post('/api/mes-donnees/suppression/', {'email': 'erreur@x.tn'}).status_code == 400
    with django_capture_on_commit_callbacks(execute=True):  # les fichiers partent après validation
        reponse = client.post('/api/mes-donnees/suppression/', {'email': patient.email.upper()})

    assert reponse.status_code == 204
    patient.refresh_from_db()
    assert not patient.is_active and patient.email.endswith('@anonyme.invalid')
    assert patient.first_name == '' and not patient.has_usable_password()
    assert not Analyse.objects.filter(pk=analyse.pk).exists()
    assert not Lesion.objects.filter(patient=patient).exists()
    assert not Message.objects.exists()
    assert not default_storage.exists(fichier)
    assert Trace.objects.filter(analyse=analyse.pk, action=Action.SUPPRESSION).exists()
    assert not Consentement.objects.filter(patient=patient, retire_le__isnull=True).exists()
    assert User.objects.filter(pk=autre_patient.pk, is_active=True).exists()
    # Un vrai jeton émis avant la suppression ne rouvre plus le compte désactivé.
    connexion = APIClient()
    connexion.credentials(HTTP_AUTHORIZATION=f'Bearer {jeton}')
    assert connexion.get('/api/mes-donnees/').status_code == 401


# API-RG13 : ces droits sont ceux du patient ; un praticien n'y accède pas
def test_droits_reserves_au_patient(praticien, client_de):
    client = client_de(praticien)
    assert client.get('/api/mes-donnees/').status_code == 403
    assert client.get('/api/mes-donnees/export/').status_code == 403
    assert (
        client.post('/api/mes-donnees/suppression/', {'email': praticien.email}).status_code == 403
    )
