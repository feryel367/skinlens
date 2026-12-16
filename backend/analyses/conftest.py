from io import BytesIO

import pytest
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.test import APIClient

from accounts.models import Role
from analyses import inference, services
from analyses.models import Analyse, Lesion

User = get_user_model()
MDP = 'Lentille-derme-42'

AUTRES = {'bcc': 0.01, 'akiec': 0.01, 'bkl': 0.01, 'df': 0.01, 'vasc': 0.01}
CERTAIN = {'mel': 0.9, 'nv': 0.05, **AUTRES}
DOUTEUX = {'mel': 0.4, 'nv': 0.3, 'bcc': 0.1, 'akiec': 0.05, 'bkl': 0.05, 'df': 0.05, 'vasc': 0.05}


def peau_bruitee(taille, ecart=60):
    """Une photo nette (beaucoup de contours) teintée couleur peau : elle passe le contrôle RM3."""
    gris = Image.effect_noise(taille, ecart)
    return Image.merge(
        'RGB',
        [
            gris.point(lambda v, k=k, b=b: round(v * k + b))
            for k, b in ((0.55, 110), (0.4, 70), (0.3, 50))
        ],
    )


@pytest.fixture(autouse=True)
def stockage_temporaire(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    settings.INFERENCE_URL = ''
    settings.SEUIL_CONFIANCE = 0.6
    return tmp_path


@pytest.fixture
def patient():
    return User.objects.create_user('sara@exemple.tn', MDP)


@pytest.fixture
def autre_patient():
    return User.objects.create_user('lina@exemple.tn', MDP)


@pytest.fixture
def praticien():
    return User.objects.create_user('dr@exemple.tn', MDP, role=Role.PRATICIEN)


@pytest.fixture
def lesion(patient):
    return Lesion.objects.create(patient=patient, localisation='dos')


@pytest.fixture
def client_de():
    def fabriquer(utilisateur):
        client = APIClient()
        client.force_authenticate(utilisateur)
        return client

    return fabriquer


@pytest.fixture
def image():
    def fabriquer(format_image='JPEG', taille=(300, 300), nom='photo-sara.jpg'):
        tampon = BytesIO()
        peau_bruitee(taille).save(tampon, format_image)
        return SimpleUploadedFile(nom, tampon.getvalue())

    return fabriquer


@pytest.fixture
def admin():
    return User.objects.create_user('admin@exemple.tn', MDP, role=Role.ADMIN)


@pytest.fixture
def nouvelle_analyse(patient, lesion, image, monkeypatch):
    """Analyse passée par le moteur, sans passer par l'API."""

    def fabriquer(probabilites=CERTAIN, lesion=lesion, type_image='smartphone'):
        prediction = inference.Prediction('efficientnet-v1', probabilites, None)
        monkeypatch.setattr(inference, 'predire', lambda *_: prediction)
        analyse = Analyse.objects.create(
            lesion=lesion,
            consentement=services.donner_consentement(lesion.patient),
            image=image(),
            type_image=type_image,
        )
        services.analyser(analyse)
        analyse.refresh_from_db()
        return analyse

    return fabriquer
