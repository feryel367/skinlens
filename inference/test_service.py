import base64
import json
from io import BytesIO

import app as service
import numpy as np
import onnx
import pytest
from fastapi.testclient import TestClient
from moteur import Moteur, couleur_constante
from onnx import TensorProto, helper, numpy_helper
from PIL import Image

CLASSES = ['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc']


def creer_modele(dossier, temperature=1.0, version='test-v1', seuil_ood=None, **options):
    """Mini réseau de test, même contrat que le vrai : logits + activations."""
    poids = np.arange(21, dtype=np.float32).reshape(7, 3) / 10
    graphe = helper.make_graph(
        [
            helper.make_node(
                'AveragePool', ['x'], ['activations'], kernel_shape=[32, 32], strides=[32, 32]
            ),
            helper.make_node('GlobalAveragePool', ['activations'], ['g']),
            helper.make_node('Flatten', ['g'], ['h']),
            helper.make_node('MatMul', ['h', 'w'], ['logits']),
        ],
        'test',
        [helper.make_tensor_value_info('x', TensorProto.FLOAT, [None, 3, 224, 224])],
        [
            helper.make_tensor_value_info('logits', TensorProto.FLOAT, None),
            helper.make_tensor_value_info('activations', TensorProto.FLOAT, None),
        ],
        [numpy_helper.from_array(poids.T, 'w')],
    )
    modele = helper.make_model(graphe, opset_imports=[helper.make_opsetid('', 17)])
    modele.ir_version = 9
    dossier.mkdir(parents=True, exist_ok=True)
    onnx.save(modele, dossier / 'modele.onnx')
    (dossier / 'meta.json').write_text(
        json.dumps(
            {
                'version': version,
                'classes': CLASSES,
                'temperature': temperature,
                'taille': 224,
                'moyenne': [0.5, 0.5, 0.5],
                'ecart': [0.25, 0.25, 0.25],
                'poids_classifieur': poids.tolist(),
                'seuil_ood': seuil_ood,
                **options,
            }
        ),
        encoding='utf-8',
    )


def jpeg():
    tampon = BytesIO()
    Image.effect_noise((300, 260), 60).convert('RGB').save(tampon, 'JPEG')
    return tampon.getvalue()


@pytest.fixture
def client(tmp_path, monkeypatch):
    creer_modele(tmp_path)
    monkeypatch.setenv('MODELE_DIR', str(tmp_path))
    with TestClient(service.app) as test_client:
        yield test_client


def envoyer(client, contenu):
    return client.post('/predire', files={'image': ('a.jpg', contenu)})


# INF-01 : le service annonce la version chargée
def test_sante_donne_la_version(client):
    assert client.get('/sante').json() == {
        'statut': 'ok',
        'modele': 'test-v1',
        'versions': ['test-v1'],
    }


# INF-02 : 7 probabilités dont la somme vaut 1
def test_prediction_complete(client):
    corps = envoyer(client, jpeg()).json()

    assert corps['modele'] == 'test-v1'
    assert set(corps['probabilites']) == set(CLASSES)
    assert sum(corps['probabilites'].values()) == pytest.approx(1)


# INF-03 : même image, même résultat
def test_prediction_deterministe(client):
    contenu = jpeg()

    assert envoyer(client, contenu).json() == envoyer(client, contenu).json()


# INF-04 : carte d'attention en PNG à la taille d'entrée
def test_carte_est_un_png_de_la_bonne_taille(client):
    carte = base64.b64decode(envoyer(client, jpeg()).json()['carte'])

    image = Image.open(BytesIO(carte))
    assert image.format == 'PNG'
    assert image.size == (224, 224)


# INF-05 : fichier illisible refusé (400)
def test_fichier_illisible_refuse(client):
    assert envoyer(client, b'pas une image').status_code == 400


# INF-06 : la calibration (température) réduit la sur-confiance
def test_temperature_reduit_la_confiance(tmp_path, monkeypatch):
    contenu = jpeg()
    scores = []
    for temperature in (1.0, 5.0):
        dossier = tmp_path / str(temperature)
        dossier.mkdir()
        creer_modele(dossier, temperature)
        monkeypatch.setenv('MODELE_DIR', str(dossier))
        with TestClient(service.app) as test_client:
            scores.append(max(envoyer(test_client, contenu).json()['probabilites'].values()))

    assert scores[1] < scores[0]


# INF-07 : fiabilité, sans modèle le service répond 503
def test_sans_modele_le_service_le_dit(tmp_path, monkeypatch):
    monkeypatch.setenv('MODELE_DIR', str(tmp_path))
    with TestClient(service.app) as test_client:
        assert test_client.get('/sante').status_code == 503
        assert envoyer(test_client, jpeg()).status_code == 503


# INF-08 : mosaïque des 8 canaux les plus actifs
def test_mosaique_des_activations(client):
    mosaique = base64.b64decode(envoyer(client, jpeg()).json()['activations'])

    assert Image.open(BytesIO(mosaique)).size == (4 * 64 + 3 * 4, 2 * 64 + 4)


def envoyer_version(client, version):
    return client.post('/predire', files={'image': ('a.jpg', jpeg())}, data={'version': version})


# INF-09 : B11, plusieurs versions et retour arrière
def test_plusieurs_versions_et_choix_explicite(tmp_path, monkeypatch):
    creer_modele(tmp_path / 'v1', version='v1')
    creer_modele(tmp_path / 'v2', version='v2', temperature=3.0)
    monkeypatch.setenv('MODELE_DIR', str(tmp_path))
    monkeypatch.setenv('MODELE_DEFAUT', 'ensemble')
    with TestClient(service.app) as test_client:
        assert test_client.get('/sante').json()['versions'] == ['ensemble', 'v1', 'v2']
        assert envoyer(test_client, jpeg()).json()['modele'] == 'ensemble'  # défaut réglé
        assert envoyer_version(test_client, 'v1').json()['modele'] == 'v1'  # retour arrière
        assert envoyer_version(test_client, 'v9').status_code == 404


# INF-10 : RM3, image hors domaine signalée selon le seuil
def test_hors_domaine_selon_le_seuil(tmp_path, monkeypatch):
    creer_modele(tmp_path / 'strict', version='strict', seuil_ood=-1e9)  # tout est rejeté
    creer_modele(tmp_path / 'souple', version='souple', seuil_ood=1e9)  # rien n'est rejeté
    monkeypatch.setenv('MODELE_DIR', str(tmp_path))
    with TestClient(service.app) as test_client:
        assert envoyer_version(test_client, 'strict').json()['hors_domaine'] is True
        assert envoyer_version(test_client, 'souple').json()['hors_domaine'] is False


# INF-11 : RM3, contrôle désactivé pour un ancien modèle
def test_sans_seuil_le_controle_est_desactive(client):
    assert envoyer(client, jpeg()).json()['hors_domaine'] is False


# INF-12 : TTA, les 8 vues passent en un seul lot, leur moyenne est calibrée comme en entraînement
def test_tta_un_lot_de_huit_vues(tmp_path):
    creer_modele(tmp_path / 'simple', version='simple')
    creer_modele(tmp_path / 'tta', version='tta', tta=True)
    contenu = jpeg()

    simple, tta = (
        Moteur(tmp_path / 'simple').predire(contenu),
        Moteur(tmp_path / 'tta').predire(contenu),
    )

    # Le mini réseau moyenne les pixels : il ignore l'orientation, les 8 vues donnent pareil.
    for classe in CLASSES:
        assert tta['probabilites'][classe] == pytest.approx(
            simple['probabilites'][classe], abs=1e-5
        )


# INF-13 : un mélanome manqué coûte plus qu'une fausse alerte, « mel » est retenu dès son seuil
def test_seuil_melanome(tmp_path):
    creer_modele(tmp_path / 'argmax', version='argmax')
    creer_modele(tmp_path / 'prudent', version='prudent', seuil_melanome=0.0)
    contenu = jpeg()

    sans_seuil = Moteur(tmp_path / 'argmax').predire(contenu)
    probabilites = sans_seuil['probabilites']

    assert sans_seuil['classe'] == max(probabilites, key=probabilites.get)
    assert Moteur(tmp_path / 'prudent').predire(contenu)['classe'] == 'mel'


def photo_unie(couleur):
    tampon = BytesIO()
    Image.new('RGB', (300, 300), couleur).save(tampon, 'PNG')
    return tampon.getvalue()


# INF-14 : le domaine envoyé choisit ses réglages ; sans réglage propre, les réglages communs
def test_reglages_par_domaine(tmp_path):
    creer_modele(tmp_path, domaines={'smartphone': {'temperature': 1000.0}})
    moteur = Moteur(tmp_path)
    contenu = jpeg()

    commun = moteur.predire(contenu, 'dermoscopique')['probabilites']
    smartphone = moteur.predire(contenu, 'smartphone')['probabilites']

    assert max(smartphone.values()) == pytest.approx(1 / 7, abs=1e-3)  # T énorme : scores à plat
    assert max(commun.values()) > max(smartphone.values())


# INF-15 : couleur constante, la dominante jaune disparaît et la prédiction ne change plus
def test_couleur_constante(tmp_path):
    jaune = np.full((10, 10, 3), (180, 160, 110), dtype=np.float32)
    assert np.allclose(couleur_constante(jaune), 150, atol=0.5)  # gris neutre de même luminosité

    creer_modele(tmp_path, couleur_constante=True)
    moteur = Moteur(tmp_path)
    neutre = moteur.predire(photo_unie((150, 150, 150)))['probabilites']
    corrigee = moteur.predire(photo_unie((180, 160, 110)))['probabilites']
    for classe in CLASSES:
        assert corrigee[classe] == pytest.approx(neutre[classe], abs=1e-3)


# INF-16 : XAI, une carte transparente pour chacune des 3 premières classes
def test_cartes_des_trois_premieres_classes(client):
    corps = envoyer(client, jpeg()).json()

    probabilites = corps['probabilites']
    trois = sorted(probabilites, key=probabilites.get, reverse=True)[:3]
    assert set(corps['cartes']) == set(trois)
    carte = Image.open(BytesIO(base64.b64decode(corps['cartes'][trois[0]])))
    assert carte.mode == 'RGBA'
    assert carte.size == (224, 224)  # la taille de l'image vue par le modèle


# INF-17 : supervision, /metrics réservé à Prometheus ; durée, classe et confiance mesurées
def test_metriques_du_modele(client, monkeypatch):
    assert client.get('/metrics').status_code == 403
    monkeypatch.setenv('METRIQUES_JETON', 'jeton-de-test')
    assert client.get('/metrics', headers={'Authorization': 'Bearer faux'}).status_code == 403

    reponse = client.post(
        '/predire', files={'image': ('a.jpg', jpeg())}, data={'type_image': 'smartphone'}
    )
    classe = reponse.json()['classe']
    texte = client.get('/metrics', headers={'Authorization': 'Bearer jeton-de-test'}).text

    assert (
        f'skinlens_inference_predictions_total{{classe="{classe}",type_image="smartphone"' in texte
    )
    assert 'skinlens_inference_duree_secondes_count{type_image="smartphone"}' in texte
    assert 'skinlens_inference_confiance_bucket' in texte
    assert 'skinlens_inference_modeles_charges 1.0' in texte


# INF-18 : en production, la version par défaut et les threads ONNX se règlent par l'environnement
def test_version_par_defaut_et_threads(tmp_path, monkeypatch):
    creer_modele(tmp_path / 'v1', version='v1')
    creer_modele(tmp_path / 'v2', version='v2')
    monkeypatch.setenv('MODELE_DIR', str(tmp_path))
    monkeypatch.setenv('MODELE_DEFAUT', 'v1')
    monkeypatch.setenv('ONNX_THREADS', '2')
    with TestClient(service.app) as test_client:
        assert envoyer(test_client, jpeg()).json()['modele'] == 'v1'
        options = service.app.state.moteurs['v1'].session.get_session_options()
        assert options.intra_op_num_threads == 2


def test_calculs_simultanes_bornes(client, monkeypatch):
    """Sous charge, au plus MAX_CALCULS prédictions à la fois : mémoire du pod bornée."""
    import threading
    import time

    monkeypatch.setattr(service, 'CALCULS', threading.BoundedSemaphore(2))
    moteur_reel = service.moteur()
    vrai_predire = moteur_reel.predire
    en_cours, maximum, verrou = 0, 0, threading.Lock()

    def predire_lent(*args, **kwargs):
        nonlocal en_cours, maximum
        with verrou:
            en_cours += 1
            maximum = max(maximum, en_cours)
        time.sleep(0.2)
        with verrou:
            en_cours -= 1
        return vrai_predire(*args, **kwargs)

    monkeypatch.setattr(moteur_reel, 'predire', predire_lent)
    image = jpeg()
    codes = []
    fils = [
        threading.Thread(target=lambda: codes.append(envoyer(client, image).status_code))
        for _ in range(6)
    ]
    [f.start() for f in fils]
    [f.join() for f in fils]
    assert codes == [200] * 6
    assert maximum == 2
