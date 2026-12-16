import hmac
import os
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, Header, HTTPException, Response, UploadFile
from moteur import Moteur, MoteurEnsemble
from PIL import UnidentifiedImageError
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

DOSSIER_DEFAUT = Path(__file__).parent / 'modeles'


def lire_env(fichier=Path(__file__).parent / '.env'):
    if fichier.exists():
        for ligne in fichier.read_text(encoding='utf-8').splitlines():
            cle, _, valeur = ligne.partition('=')
            if cle.strip() and not cle.lstrip().startswith('#'):
                os.environ.setdefault(cle.strip(), valeur.strip())


lire_env()
TYPES = {'dermoscopique', 'smartphone'}

DUREE = Histogram(
    'skinlens_inference_duree_secondes',
    "Durée d'une prédiction (8 vues TTA et cartes comprises)",
    ['type_image'],
    buckets=(0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 2, 5),
)
PREDICTIONS = Counter(
    'skinlens_inference_predictions_total',
    'Prédictions, par classe retenue',
    ['classe', 'type_image', 'version'],
)
CONFIANCE = Histogram(
    'skinlens_inference_confiance',
    'Probabilité de la classe retenue',
    buckets=(0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0),
)
HORS_DOMAINE = Counter(
    'skinlens_inference_hors_domaine_total', 'Images refusées hors domaine', ['type_image']
)
ERREURS = Counter('skinlens_inference_erreurs_total', 'Prédictions en échec', ['raison'])
CALCULS = threading.BoundedSemaphore(int(os.environ.get('MAX_CALCULS', '2')))
MODELES = Gauge('skinlens_inference_modeles_charges', 'Versions du modèle chargées')


def charger_modeles(dossier):
    dossier = Path(dossier)
    candidats = [dossier] if (dossier / 'meta.json').exists() else sorted(dossier.glob('*/'))
    moteurs = {}
    for candidat in candidats:
        if (candidat / 'meta.json').exists():
            moteur = Moteur(candidat)
            moteurs[moteur.version] = moteur
    return moteurs


@asynccontextmanager
async def cycle_de_vie(application):
    moteurs = charger_modeles(os.environ.get('MODELE_DIR', DOSSIER_DEFAUT))
    if len(moteurs) >= 2:
        moteurs['ensemble'] = MoteurEnsemble(moteurs.values())
    application.state.moteurs = moteurs
    MODELES.set(len(moteurs))
    yield


app = FastAPI(title="SkinLens - service d'inférence", lifespan=cycle_de_vie)


def moteur(version=None):
    moteurs = app.state.moteurs
    if not moteurs:
        raise HTTPException(503, 'Aucun modèle chargé.')
    if version is None:
        defaut = os.environ.get('MODELE_DEFAUT')
        return moteurs[defaut if defaut in moteurs else max(moteurs)]
    if version not in moteurs:
        raise HTTPException(404, f'Version inconnue : {version}.')
    return moteurs[version]


@app.get('/sante')
def sante():
    return {'statut': 'ok', 'modele': moteur().version, 'versions': sorted(app.state.moteurs)}


@app.post('/predire')
def predire(
    image: UploadFile,
    version: str | None = Form(None),
    type_image: str | None = Form(None),
):
    choisi = moteur(version)
    domaine = type_image if type_image in TYPES else 'autre'
    try:
        with CALCULS:
            debut = time.perf_counter()
            resultat = choisi.predire(image.file.read(), type_image)
    except UnidentifiedImageError as erreur:
        ERREURS.labels('image_illisible').inc()
        raise HTTPException(400, 'Image illisible.') from erreur
    DUREE.labels(domaine).observe(time.perf_counter() - debut)
    if resultat['hors_domaine']:
        HORS_DOMAINE.labels(domaine).inc()
    else:
        PREDICTIONS.labels(resultat['classe'], domaine, resultat['modele']).inc()
        CONFIANCE.observe(resultat['probabilites'][resultat['classe']])
    return resultat


@app.get('/metrics', include_in_schema=False)
def metriques(authorization: str = Header('')):
    jeton = os.environ.get('METRIQUES_JETON', '')
    if not (jeton and hmac.compare_digest(authorization.encode(), f'Bearer {jeton}'.encode())):
        raise HTTPException(403, 'Accès refusé.')
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
