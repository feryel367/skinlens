"""Règles métier pures : ni Django ni base de données, donc testables seules."""

import math
from datetime import timedelta

TAILLE_MAX = 10 * 1024 * 1024
COTE_MIN = 224
COTE_MAX = 8000
FORMATS = {'JPEG', 'PNG'}

# Variance du laplacien au centre (qualite.py). La dermoscopie, plus lisse, tolère moins.
NETTETE_MIN = {'dermoscopique': 1.5, 'smartphone': 2.0}
LUMINOSITE_MIN = 30
LUMINOSITE_MAX = 235
# Part de peau minimale : la plus faible vraie peau mesurée vaut 0,063, une capture d'écran 0,016.
PEAU_MIN = 0.03

STATUTS_VERROUILLES = {'validee', 'cloturee'}


def date_apparition_valide(date, aujourdhui):
    return date is None or date <= aujourdhui


def erreur_image(format_image, taille, largeur, hauteur):
    """Contrôle technique du fichier. La qualité médicale (RM3) viendra avec le modèle."""
    if format_image not in FORMATS:
        return 'Formats acceptés : JPEG, PNG, HEIC ou WebP.'
    if taille > TAILLE_MAX:
        return "L'image dépasse 10 Mo."
    if min(largeur, hauteur) < COTE_MIN:
        return f'Image trop petite : {COTE_MIN} pixels minimum par côté.'
    if max(largeur, hauteur) > COTE_MAX:
        return f'Image trop grande : {COTE_MAX} pixels maximum par côté.'
    return None


def nombre(valeur):
    return f'{valeur:.1f}'.replace('.', ',')


def erreur_qualite(nettete, luminosite, type_image):
    """RM3 : refuse une photo floue, trop sombre ou surexposée, avec la mesure et le seuil."""
    seuil = NETTETE_MIN[type_image]
    if nettete < seuil:
        return (
            f'Image trop floue (netteté {nombre(nettete)}, minimum {nombre(seuil)}) : '
            'reprenez la photo en faisant la mise au point sur la lésion.'
        )
    if luminosite < LUMINOSITE_MIN:
        return (
            f'Image trop sombre (luminosité {luminosite:.0f}, minimum {LUMINOSITE_MIN}) : '
            'reprenez la photo avec plus de lumière.'
        )
    if luminosite > LUMINOSITE_MAX:
        return (
            f'Image surexposée (luminosité {luminosite:.0f}, maximum {LUMINOSITE_MAX}) : '
            'reprenez la photo sans flash direct.'
        )
    return None


def erreur_peau(part):
    """RM3 : une photo qui ne montre pas de peau est refusée tout de suite, avec un conseil."""
    if part < PEAU_MIN:
        return (
            'La photo ne semble pas montrer de peau : cadrez la lésion au centre, '
            'à la lumière du jour, sans filtre ni capture d’écran.'
        )
    return None


def est_incertaine(score, seuil):
    """RM2 : le seuil lui-même est considéré comme suffisant."""
    return score < seuil


def erreur_validation(classe_retenue, classe_predite, commentaire):
    """RM4 : contredire le modèle engage le praticien, il doit dire pourquoi."""
    if classe_retenue != classe_predite and not commentaire.strip():
        return 'Expliquez la correction : le commentaire est obligatoire.'
    return None


def matrice_confusion(paires, classes):
    """Lignes : classe retenue par le praticien. Colonnes : classe prédite par le modèle."""
    rang = {classe: indice for indice, classe in enumerate(classes)}
    matrice = [[0] * len(classes) for _ in classes]
    for retenue, predite, nombre in paires:
        matrice[rang[retenue]][rang[predite]] += nombre
    return matrice


def periode_precedente(du, au):
    """La période de même durée juste avant [du, au] : base de comparaison des indicateurs."""
    duree = au - du
    fin = du - timedelta(days=1)
    return fin - duree, fin


def incertitude(valeurs):
    """Doute du modèle entre 0 et 1 : marge entre les deux premières classes, et entropie."""
    triees = sorted(valeurs, reverse=True)
    entropie = -sum(p * math.log(p) for p in valeurs if p > 0) / math.log(len(valeurs))
    return triees[0] - triees[1], entropie


def resultat_visible(statut, incertaine):
    """RM2 : une prédiction incertaine reste cachée jusqu'à la validation du praticien."""
    if statut == 'soumise':
        return False
    return not incertaine or statut in STATUTS_VERROUILLES
