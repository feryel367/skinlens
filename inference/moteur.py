import base64
import json
import os
from io import BytesIO
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

CANAUX_AFFICHES = 8
COTE_CANAL = 64
ESPACE = 4


def png_base64(image):
    tampon = BytesIO()
    image.save(tampon, 'PNG')
    return base64.b64encode(tampon.getvalue()).decode()


def vues_tta(pixels):
    tournees = [np.rot90(pixels, k, axes=(0, 1)) for k in range(4)]
    return tournees + [vue[:, ::-1] for vue in tournees]


def couleur_constante(pixels, p=6):
    norme = np.power(np.mean(np.power(pixels, p), axis=(0, 1)), 1 / p)
    return np.clip(pixels * norme.mean() / np.maximum(norme, 1e-6), 0, 255)


def softmax(valeurs):
    exposants = np.exp(valeurs - valeurs.max())
    return exposants / exposants.sum()


def decider(classes, probabilites, seuil_melanome=None):
    melanome = classes.index('mel')
    if seuil_melanome is not None and probabilites[melanome] >= seuil_melanome:
        return melanome
    return int(probabilites.argmax())


def plus_prudent(seuils):
    return min((seuil for seuil in seuils if seuil is not None), default=None)


class MoteurEnsemble:
    def __init__(self, moteurs):
        self.moteurs = list(moteurs)
        self.version = 'ensemble'
        self.reference = max(self.moteurs, key=lambda moteur: moteur.taille)
        self.classes = self.reference.classes

    def seuil_melanome(self, type_image):
        return plus_prudent(moteur.reglage(type_image)[2] for moteur in self.moteurs)

    def predire(self, contenu, type_image=None):
        resultats = [moteur.predire(contenu, type_image) for moteur in self.moteurs]
        probabilites = np.mean(
            [[r['probabilites'][classe] for classe in self.classes] for r in resultats], axis=0
        )
        retenue = decider(self.classes, probabilites, self.seuil_melanome(type_image))
        reference = resultats[self.moteurs.index(self.reference)]
        return {
            'modele': self.version,
            'classe': self.classes[retenue],
            'energie': float(np.mean([r['energie'] for r in resultats])),
            'hors_domaine': any(r['hors_domaine'] for r in resultats),
            'probabilites': dict(zip(self.classes, probabilites.tolist(), strict=True)),
            'carte': reference['carte'],
            'cartes': reference['cartes'],
            'activations': reference['activations'],
        }


def options_onnx():
    options = ort.SessionOptions()
    options.intra_op_num_threads = int(os.environ.get('ONNX_THREADS', '0'))
    options.inter_op_num_threads = 1
    options.add_session_config_entry('session.intra_op.allow_spinning', '0')
    return options


class Moteur:
    def __init__(self, dossier):
        dossier = Path(dossier)
        meta = json.loads((dossier / 'meta.json').read_text(encoding='utf-8'))
        self.version = meta['version']
        self.classes = meta['classes']
        self.temperature = meta['temperature']
        self.taille = meta['taille']
        self.moyenne = np.array(meta['moyenne'], dtype=np.float32)
        self.ecart = np.array(meta['ecart'], dtype=np.float32)
        self.poids = np.array(meta['poids_classifieur'], dtype=np.float32)
        self.seuil_ood = meta.get('seuil_ood')
        self.tta = meta.get('tta', False)
        self.seuil_melanome = meta.get('seuil_melanome')
        self.couleur = meta.get('couleur_constante', False)
        self.domaines = meta.get('domaines') or {}
        self.session = ort.InferenceSession(
            str(dossier / 'modele.onnx'),
            sess_options=options_onnx(),
            providers=['CPUExecutionProvider'],
        )

    def reglage(self, type_image):
        propre = self.domaines.get(type_image, {})
        return (
            propre.get('temperature', self.temperature),
            propre.get('seuil_ood', self.seuil_ood),
            propre.get('seuil_melanome', self.seuil_melanome),
        )

    def predire(self, contenu, type_image=None):
        temperature, seuil_ood, seuil_melanome = self.reglage(type_image)
        taille = (self.taille, self.taille)
        image = Image.open(BytesIO(contenu)).convert('RGB').resize(taille, Image.BILINEAR)
        pixels = np.asarray(image, dtype=np.float32)
        if self.couleur:
            pixels = couleur_constante(pixels)
        pixels = (pixels / 255 - self.moyenne) / self.ecart
        vues = vues_tta(pixels) if self.tta else [pixels]
        entree = np.stack([vue.transpose(2, 0, 1) for vue in vues])
        nom_entree = self.session.get_inputs()[0].name
        logits, activations = self.session.run(None, {nom_entree: entree})
        moyenne = logits.mean(axis=0)

        probabilites = softmax(moyenne / temperature)
        retenue = decider(self.classes, probabilites, seuil_melanome)
        energie = self.energie(moyenne, temperature)
        premieres = [int(k) for k in np.argsort(probabilites)[::-1][:3]]
        if retenue not in premieres:
            premieres = [retenue, *premieres[:2]]
        return {
            'modele': self.version,
            'classe': self.classes[retenue],
            'energie': energie,
            'hors_domaine': seuil_ood is not None and energie > seuil_ood,
            'probabilites': {
                classe: float(valeur)
                for classe, valeur in zip(self.classes, probabilites, strict=True)
            },
            'carte': self._carte(image, activations[0], retenue),
            'cartes': {
                self.classes[k]: png_base64(self._chaleur(image.size, activations[0], k))
                for k in premieres
            },
            'activations': self._mosaique(activations[0]),
        }

    def energie(self, logits, temperature=None):
        temperature = temperature or self.temperature
        mise_a_echelle = logits / temperature
        maximum = mise_a_echelle.max()
        somme = maximum + np.log(np.exp(mise_a_echelle - maximum).sum())
        return float(-temperature * somme)

    def _masque(self, taille, activations, classe):
        chaleur = np.clip(np.tensordot(self.poids[classe], activations, axes=(0, 0)), 0, None)
        if chaleur.max() > 0:
            chaleur = chaleur / chaleur.max()
        return Image.fromarray(np.uint8(chaleur * 180)).resize(taille, Image.BILINEAR)

    def _carte(self, image, activations, classe):
        rouge = Image.new('RGB', image.size, (200, 30, 30))
        return png_base64(
            Image.composite(rouge, image, self._masque(image.size, activations, classe))
        )

    def _chaleur(self, taille, activations, classe):
        chaleur = Image.new('RGBA', taille, (200, 30, 30, 0))
        chaleur.putalpha(self._masque(taille, activations, classe))
        return chaleur

    def _mosaique(self, activations):
        forces = activations.mean(axis=(1, 2))
        canaux = np.argsort(forces)[::-1][:CANAUX_AFFICHES]
        colonnes = CANAUX_AFFICHES // 2
        pas = COTE_CANAL + ESPACE
        mosaique = Image.new('RGB', (colonnes * pas - ESPACE, 2 * pas - ESPACE), 'white')
        for rang, canal in enumerate(canaux):
            carte = activations[canal]
            etendue = carte.max() - carte.min()
            gris = (carte - carte.min()) / etendue if etendue > 0 else np.zeros_like(carte)
            vignette = Image.fromarray(np.uint8(gris * 255)).resize(
                (COTE_CANAL, COTE_CANAL), Image.NEAREST
            )
            couleur = ImageOps.colorize(vignette, black='#10202e', white='#f2c94c')
            mosaique.paste(couleur, ((rang % colonnes) * pas, (rang // colonnes) * pas))
        return png_base64(mosaique)
