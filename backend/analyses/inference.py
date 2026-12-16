"""Port d'inférence : le reste du code ignore si le modèle est réel ou simulé."""

import base64
import hashlib
import random
from dataclasses import dataclass, field

import requests
from django.conf import settings

MODELE_SIMULE = 'simulation'
CLASSES = ('akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc')


class MoteurIndisponible(Exception):
    pass


@dataclass(frozen=True)
class Prediction:
    modele: str
    probabilites: dict
    carte: bytes | None = None
    activations: bytes | None = None
    hors_domaine: bool = False
    # Classe choisie par le modèle (seuil mélanome) ; sans elle, la plus probable.
    classe: str | None = None
    # Cartes transparentes des classes les plus probables (code -> PNG), pour l'AI Lab.
    cartes: dict = field(default_factory=dict)

    @property
    def classe_retenue(self):
        if self.classe in self.probabilites:
            return self.classe
        return max(self.probabilites, key=self.probabilites.get)


def predire(contenu, type_image, version=None):
    """`version` : celle choisie par l'administrateur ; sans elle, le service prend la sienne."""
    if not settings.INFERENCE_URL:
        return _simule(contenu)
    return _distant(contenu, type_image, version)


def _simule(contenu):
    """Sans valeur médicale : déterministe pour qu'une même image donne le même résultat."""
    graine = int.from_bytes(hashlib.sha256(contenu).digest()[:8])
    # Faux positif Bandit B311 : hasard reproductible pour la simulation, sans usage de sécurité.
    tirage = random.Random(graine)  # nosec B311
    poids = [tirage.gammavariate(0.6, 1) for _ in CLASSES]
    total = sum(poids)
    return Prediction(MODELE_SIMULE, {c: p / total for c, p in zip(CLASSES, poids, strict=True)})


def _distant(contenu, type_image, version):
    donnees = {'type_image': type_image, **({'version': version} if version else {})}
    try:
        reponse = requests.post(
            f'{settings.INFERENCE_URL.rstrip("/")}/predire',
            files={'image': contenu},
            data=donnees,
            timeout=(2, 30),
        )
        reponse.raise_for_status()
        corps = reponse.json()
        carte, activations = corps.get('carte'), corps.get('activations')
        prediction = Prediction(
            corps['modele'],
            corps['probabilites'],
            base64.b64decode(carte) if carte else None,
            base64.b64decode(activations) if activations else None,
            bool(corps.get('hors_domaine', False)),
            corps.get('classe'),
            {
                code: base64.b64decode(png)
                for code, png in (corps.get('cartes') or {}).items()
                if code in CLASSES
            },
        )
    except (requests.RequestException, ValueError, KeyError, TypeError) as erreur:
        raise MoteurIndisponible from erreur
    if set(prediction.probabilites) != set(CLASSES):
        raise MoteurIndisponible('Classes inattendues.')
    return prediction
