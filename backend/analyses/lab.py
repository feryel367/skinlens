"""AI Analysis Lab : ce que le modèle a reçu, ce qu'il a regardé, et à quel point il doute."""

from io import BytesIO

from django.conf import settings
from PIL import Image

from analyses import domain

TAILLE_ENTREE = 224  # même redimensionnement que le service d'inférence (inference/moteur.py)
MOYENNE = [0.485, 0.456, 0.406]
ECART = [0.229, 0.224, 0.225]
CASES = 32


def vue_du_modele(analyse):
    """L'image telle que le réseau la reçoit : 224 × 224, déformée si elle n'était pas carrée."""
    with analyse.image.open('rb') as fichier, Image.open(fichier) as image:
        origine = image.size
        vue = image.convert('RGB').resize((TAILLE_ENTREE, TAILLE_ENTREE))
    return vue, origine


def histogramme(image):
    """Répartition des intensités par canal, regroupée en 32 cases (au lieu de 256)."""
    brut = image.histogram()
    canaux = [brut[i * 256 : (i + 1) * 256] for i in range(3)]
    largeur = 256 // CASES
    return {
        nom: [sum(canal[c * largeur : (c + 1) * largeur]) for c in range(CASES)]
        for nom, canal in zip('rgb', canaux, strict=True)
    }


def png(image):
    tampon = BytesIO()
    image.save(tampon, 'PNG')
    return tampon.getvalue()


def rapport_lab(analyse, version):
    vue, origine = vue_du_modele(analyse)
    probabilites = sorted(analyse.probabilites.all(), key=lambda p: p.valeur, reverse=True)
    scores = [
        {'code': p.classe.code, 'libelle': p.classe.libelle, 'valeur': p.valeur}
        for p in probabilites
    ]
    marge, entropie = (
        domain.incertitude([p.valeur for p in probabilites]) if scores else (None, None)
    )
    return {
        'pretraitement': {
            'origine': origine,
            'taille': TAILLE_ENTREE,
            'moyenne': MOYENNE,
            'ecart': ECART,
            'histogramme': histogramme(vue),
        },
        'qualite': {
            'type_image': analyse.type_image,
            'nettete': analyse.nettete,
            'nettete_min': domain.NETTETE_MIN[analyse.type_image],
            'luminosite': analyse.luminosite,
            'luminosite_min': domain.LUMINOSITE_MIN,
            'luminosite_max': domain.LUMINOSITE_MAX,
            'part_peau': analyse.part_peau,
            'part_peau_min': domain.PEAU_MIN,
            'image_atypique': analyse.image_atypique,
        },
        'scores': scores,
        'seuil': settings.SEUIL_CONFIANCE,
        'marge': marge,
        'entropie': entropie,
        'inference': {
            'modele': analyse.modele,
            'duree_ms': analyse.duree_inference_ms,
            'version': version,
        },
        'a_carte': bool(analyse.carte),
        # Classes qui ont une carte transparente, de la plus probable à la moins probable.
        'cartes_classes': [
            carte.classe.code
            for carte in sorted(
                analyse.cartes_classes.select_related('classe'),
                key=lambda carte: [s['code'] for s in scores].index(carte.classe.code),
            )
        ],
        'a_activations': bool(analyse.activations),
    }
