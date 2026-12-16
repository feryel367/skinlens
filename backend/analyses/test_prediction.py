import base64
from io import BytesIO

import pytest
import requests
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image, ImageFilter

from analyses import inference, services
from analyses.conftest import CERTAIN, DOUTEUX, peau_bruitee
from analyses.models import Analyse, ClasseLesion, Probabilite, StatutAnalyse

pytestmark = [pytest.mark.api, pytest.mark.django_db]


def url_analyses(lesion):
    return f'/api/lesions/{lesion.pk}/analyses/'


def soumettre(client, lesion, fichier, type_image='smartphone'):
    return client.post(
        url_analyses(lesion), {'image': fichier, 'type_image': type_image}, format='multipart'
    )


def fichier_de(image_pil):
    tampon = BytesIO()
    image_pil.save(tampon, 'JPEG')
    return SimpleUploadedFile('a.jpg', tampon.getvalue())


def moteur(monkeypatch, probabilites, carte=None, modele='efficientnet-v1'):
    monkeypatch.setattr(
        inference,
        'predire',
        lambda *_: inference.Prediction(modele, probabilites, carte),
    )


def moteur_en_panne(*_):
    raise inference.MoteurIndisponible


@pytest.fixture
def client(patient, client_de):
    services.donner_consentement(patient)
    return client_de(patient)


# INT-P01
def test_les_sept_classes_sont_en_base():
    assert ClasseLesion.objects.count() == 7
    assert ClasseLesion.objects.get(code='mel').est_maligne is True


# API-P01 : US3.1
def test_resultat_certain_visible(client, lesion, image, monkeypatch):
    moteur(monkeypatch, CERTAIN)

    corps = soumettre(client, lesion, image()).json()

    assert corps['statut'] == StatutAnalyse.ANALYSEE
    assert corps['est_incertaine'] is False
    assert corps['resultat']['classe']['libelle'] == 'Mélanome'
    assert corps['resultat']['score'] == 0.9
    valeurs = [p['valeur'] for p in corps['resultat']['probabilites']]
    assert len(valeurs) == 7
    assert valeurs == sorted(valeurs, reverse=True)


# API-P02 : RM2, aucune fuite de la classe
def test_resultat_incertain_masque(client, lesion, image, monkeypatch):
    moteur(monkeypatch, DOUTEUX)

    reponse = soumettre(client, lesion, image())

    assert reponse.json()['est_incertaine'] is True
    assert reponse.json()['resultat'] is None
    assert 'Mélanome' not in reponse.content.decode()
    assert Analyse.objects.get().classe_predite.code == 'mel'


# API-P03 : RM2, aussi dans la liste
def test_incertain_masque_dans_la_liste(client, lesion, image, monkeypatch):
    moteur(monkeypatch, DOUTEUX)
    soumettre(client, lesion, image())

    assert client.get(url_analyses(lesion)).json()['results'][0]['resultat'] is None


# API-P04 : RM2, visible une fois validée
def test_incertain_visible_apres_validation(client, lesion, image, monkeypatch):
    moteur(monkeypatch, DOUTEUX)
    identifiant = soumettre(client, lesion, image()).json()['id']
    Analyse.objects.update(statut=StatutAnalyse.VALIDEE)

    assert (
        client.get(f'/api/analyses/{identifiant}/').json()['resultat']['classe']['libelle']
        == 'Mélanome'
    )


# API-P05 : déclaration honnête du moteur
def test_moteur_simule_declare(client, lesion, image):
    assert soumettre(client, lesion, image()).json()['modele'] == inference.MODELE_SIMULE


# UNIT-P01
@pytest.mark.unitaire
def test_simulation_deterministe_et_normalisee():
    premiere = inference.predire(b'image', 'smartphone')

    assert premiere == inference.predire(b'image', 'smartphone')
    assert sum(premiere.probabilites.values()) == pytest.approx(1)
    assert set(premiere.probabilites) == set(inference.CLASSES)


# API-Q01 : RM3
def test_image_floue_refusee_et_non_stockee(client, lesion, stockage_temporaire):
    floue = Image.effect_noise((400, 400), 60).filter(ImageFilter.GaussianBlur(12)).convert('RGB')

    reponse = soumettre(client, lesion, fichier_de(floue))

    assert reponse.status_code == 400
    assert 'floue' in reponse.json()['image'][0]
    assert not Analyse.objects.exists()
    assert [c for c in stockage_temporaire.rglob('*') if c.is_file()] == []


# API-Q02 : RM3
def test_image_noire_refusee(client, lesion):
    reponse = soumettre(client, lesion, fichier_de(Image.new('RGB', (400, 400), 'black')))

    assert reponse.status_code == 400


# API-Q03 : RM3
def test_image_nette_acceptee(client, lesion, image):
    assert soumettre(client, lesion, image(), 'dermoscopique').status_code == 201


# API-P06 : fiabilité
def test_moteur_en_panne_garde_l_analyse(client, lesion, image, monkeypatch):
    monkeypatch.setattr(inference, 'predire', moteur_en_panne)

    reponse = soumettre(client, lesion, image())

    assert reponse.status_code == 201
    assert reponse.json()['statut'] == StatutAnalyse.SOUMISE
    assert reponse.json()['resultat'] is None


# API-P07 : fiabilité
def test_relance_apres_panne(client, lesion, image, monkeypatch):
    monkeypatch.setattr(inference, 'predire', moteur_en_panne)
    identifiant = soumettre(client, lesion, image()).json()['id']

    moteur(monkeypatch, CERTAIN)
    reponse = client.post(f'/api/analyses/{identifiant}/relancer/')

    assert reponse.status_code == 200
    assert reponse.json()['statut'] == StatutAnalyse.ANALYSEE


# API-P08
def test_relance_encore_en_panne(client, lesion, image, monkeypatch):
    monkeypatch.setattr(inference, 'predire', moteur_en_panne)
    identifiant = soumettre(client, lesion, image()).json()['id']

    assert client.post(f'/api/analyses/{identifiant}/relancer/').status_code == 503


# API-P09
def test_relance_refusee_si_deja_traitee(client, lesion, image):
    identifiant = soumettre(client, lesion, image()).json()['id']

    assert client.post(f'/api/analyses/{identifiant}/relancer/').status_code == 409
    assert Probabilite.objects.count() == 7


# API-P10 : RM1
def test_relance_refusee_apres_retrait(client, patient, lesion, image, monkeypatch):
    monkeypatch.setattr(inference, 'predire', moteur_en_panne)
    identifiant = soumettre(client, lesion, image()).json()['id']
    services.retirer_consentement(patient)

    assert client.post(f'/api/analyses/{identifiant}/relancer/').status_code == 403


# API-P11 : RM5
def test_relance_d_un_autre_invisible(client, autre_patient, client_de, lesion, image):
    identifiant = soumettre(client, lesion, image()).json()['id']

    autre = client_de(autre_patient)

    assert autre.post(f'/api/analyses/{identifiant}/relancer/').status_code == 404


# API-P12 : statut analysée encore supprimable (droit RGPD)
def test_analyse_non_validee_supprimable(client, lesion, image, stockage_temporaire):
    identifiant = soumettre(client, lesion, image()).json()['id']

    assert client.delete(f'/api/analyses/{identifiant}/').status_code == 204
    assert not Probabilite.objects.exists()
    assert [c for c in stockage_temporaire.rglob('*') if c.is_file()] == []


# API-P13
def test_carte_stockee_sans_etre_exposee(client, lesion, image, monkeypatch):
    moteur(monkeypatch, CERTAIN, carte=b'\x89PNG-test')

    corps = soumettre(client, lesion, image()).json()

    assert Analyse.objects.get().carte.read() == b'\x89PNG-test'
    assert 'carte' not in corps


# PERF-P01 : pas de requête N+1
def test_liste_en_requetes_constantes(client, lesion, image, django_assert_num_queries):
    for _ in range(3):
        soumettre(client, lesion, image())

    # lésion + COUNT + analyses avec classe + probabilités + classes
    with django_assert_num_queries(5):
        assert len(client.get(url_analyses(lesion)).json()['results']) == 3


class ReponseService:
    def __init__(self, corps, erreur=None):
        self.corps = corps
        self.erreur = erreur

    def raise_for_status(self):
        if self.erreur:
            raise self.erreur

    def json(self):
        return self.corps


# INT-P02 : adaptateur vers le service réel
def test_appel_du_service_distant(settings, monkeypatch):
    settings.INFERENCE_URL = 'http://inference:8001/'
    appels = []

    def poster(url, **options):
        appels.append((url, options['data']))
        return ReponseService(
            {'modele': 'v1', 'probabilites': CERTAIN, 'carte': base64.b64encode(b'png').decode()}
        )

    monkeypatch.setattr(inference.requests, 'post', poster)

    prediction = inference.predire(b'image', 'smartphone')

    assert appels == [('http://inference:8001/predire', {'type_image': 'smartphone'})]
    assert prediction.modele == 'v1'
    assert prediction.carte == b'png'


# INT-P03 : fiabilité
@pytest.mark.parametrize(
    'reponse',
    [
        ReponseService({}, requests.HTTPError()),
        ReponseService({'probabilites': CERTAIN}),
        ReponseService({'modele': 'v1', 'probabilites': {'mel': 1.0}}),
    ],
)
def test_reponse_invalide_du_service(reponse, settings, monkeypatch):
    settings.INFERENCE_URL = 'http://inference:8001'
    monkeypatch.setattr(inference.requests, 'post', lambda *_, **__: reponse)

    with pytest.raises(inference.MoteurIndisponible):
        inference.predire(b'image', 'smartphone')


# INT-P04 : fiabilité
def test_service_injoignable(settings, monkeypatch):
    settings.INFERENCE_URL = 'http://inference:8001'

    def coupure(*_, **__):
        raise requests.ConnectionError

    monkeypatch.setattr(inference.requests, 'post', coupure)

    with pytest.raises(inference.MoteurIndisponible):
        inference.predire(b'image', 'smartphone')


# INT-P05 : la version en service est transmise au service, avec le signal hors domaine
def test_version_et_hors_domaine_transmis(settings, monkeypatch):
    settings.INFERENCE_URL = 'http://inference:8001'
    appels = []

    def poster(url, **options):
        appels.append(options['data'])
        return ReponseService({'modele': 'v2', 'probabilites': CERTAIN, 'hors_domaine': True})

    monkeypatch.setattr(inference.requests, 'post', poster)

    prediction = inference.predire(b'image', 'smartphone', 'v2')

    assert appels == [{'type_image': 'smartphone', 'version': 'v2'}]
    assert prediction.hors_domaine is True


# API-Q04 : RM2, une image que le modèle ne reconnaît pas n'est jamais supprimée : elle part chez
# le praticien, signalée « atypique » et incertaine (son résultat reste caché au patient)
def test_image_atypique_gardee_pour_le_praticien(client, lesion, image, monkeypatch):
    hors_domaine = inference.Prediction('v1', CERTAIN, hors_domaine=True)
    monkeypatch.setattr(inference, 'predire', lambda *_: hors_domaine)

    reponse = soumettre(client, lesion, image())

    assert reponse.status_code == 201
    analyse = Analyse.objects.get()
    assert analyse.statut == StatutAnalyse.ANALYSEE
    assert analyse.image_atypique and analyse.est_incertaine
    assert reponse.json()['resultat'] is None


# API-Q09 : RM3, une photo sans peau (capture d'écran, document) est refusée tout de suite
def test_photo_sans_peau_refusee(client, lesion, stockage_temporaire):
    ecran = Image.effect_noise((400, 400), 60).convert('RGB')  # gris : aucune teinte de peau
    tampon = BytesIO()
    ecran.save(tampon, 'JPEG')

    reponse = soumettre(client, lesion, SimpleUploadedFile('ecran.jpg', tampon.getvalue()))

    assert reponse.status_code == 400
    assert 'peau' in reponse.json()['image'][0]
    assert not Analyse.objects.exists()
    assert [f for f in stockage_temporaire.rglob('*') if f.is_file()] == []


def photo_de_telephone(format_image):
    """Une photo nette dans un format de téléphone : JPEG multi-images, WebP ou HEIC."""
    image = peau_bruitee((600, 400))
    tampon = BytesIO()
    if format_image == 'MPO':
        image.save(tampon, 'MPO', save_all=True, append_images=[image])
    else:
        image.save(tampon, format_image)
    return SimpleUploadedFile(f'photo.{format_image.lower()}', tampon.getvalue())


# API-Q05 à Q07 : les photos de téléphone sont acceptées et enregistrées en JPEG
@pytest.mark.parametrize('format_image', ['MPO', 'WEBP', 'HEIF'])
def test_photo_de_telephone_convertie_en_jpeg(client, lesion, format_image):
    reponse = soumettre(client, lesion, photo_de_telephone(format_image))

    assert reponse.status_code == 201
    analyse = Analyse.objects.get()
    assert analyse.image.name.endswith('.jpeg')
    with analyse.image.open('rb') as fichier, Image.open(fichier) as image:
        assert image.format == 'JPEG'


# API-Q08 : RM3, le refus donne la mesure et le seuil
def test_refus_donne_la_mesure(client, lesion):
    floue = Image.effect_noise((400, 400), 60).filter(ImageFilter.GaussianBlur(12)).convert('RGB')

    message = soumettre(client, lesion, fichier_de(floue)).json()['image'][0]

    assert 'netteté' in message
    assert 'minimum 2,0' in message


# INT-P06 : la classe choisie par le modèle (seuil mélanome) est reprise, sinon la plus probable
def test_classe_choisie_par_le_service(settings, monkeypatch):
    settings.INFERENCE_URL = 'http://inference:8001'
    reponse = {'modele': 'v2', 'probabilites': CERTAIN}
    monkeypatch.setattr(inference.requests, 'post', lambda *_, **__: ReponseService(reponse))

    assert inference.predire(b'image', 'smartphone').classe_retenue == 'mel'  # la plus probable
    reponse['classe'] = 'nv'
    assert inference.predire(b'image', 'smartphone').classe_retenue == 'nv'
    reponse['classe'] = 'inconnue'
    assert inference.predire(b'image', 'smartphone').classe_retenue == 'mel'


# API-P14 : un mélanome retenu par son seuil, sous le seuil de confiance, attend le praticien (RM2)
def test_alerte_melanome_incertaine(client, lesion, image, monkeypatch):
    nevus = {**CERTAIN, 'mel': 0.3, 'nv': 0.65}
    monkeypatch.setattr(
        inference, 'predire', lambda *_: inference.Prediction('v2', nevus, classe='mel')
    )

    corps = soumettre(client, lesion, image()).json()

    analyse = Analyse.objects.get()
    assert analyse.classe_predite.code == 'mel'
    assert analyse.score == pytest.approx(0.3)
    assert corps['est_incertaine'] is True
    assert corps['resultat'] is None  # caché au patient jusqu'à l'avis du praticien


# INT-P07 : les cartes par classe du service sont décodées ; une classe inconnue est ignorée
def test_cartes_transmises(settings, monkeypatch):
    settings.INFERENCE_URL = 'http://inference:8001'
    png = base64.b64encode(b'png').decode()
    reponse = {'modele': 'v2', 'probabilites': CERTAIN, 'cartes': {'mel': png, 'inconnue': png}}
    monkeypatch.setattr(inference.requests, 'post', lambda *_, **__: ReponseService(reponse))

    assert inference.predire(b'image', 'smartphone').cartes == {'mel': b'png'}
