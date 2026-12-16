from datetime import date, timedelta
from io import BytesIO

import pytest
from PIL import Image, ImageFilter

from analyses.domain import (
    COTE_MAX,
    COTE_MIN,
    LUMINOSITE_MAX,
    LUMINOSITE_MIN,
    NETTETE_MIN,
    TAILLE_MAX,
    date_apparition_valide,
    erreur_image,
    erreur_peau,
    erreur_qualite,
    erreur_validation,
    est_incertaine,
    incertitude,
    matrice_confusion,
    periode_precedente,
    resultat_visible,
)
from analyses.qualite import mesurer, part_de_peau

pytestmark = pytest.mark.unitaire

AUJOURDHUI = date(2026, 11, 8)


# UNIT-D01 : valeurs limites
@pytest.mark.parametrize(
    ('valeur', 'attendu'),
    [
        (None, True),
        (AUJOURDHUI - timedelta(days=1), True),
        (AUJOURDHUI, True),
        (AUJOURDHUI + timedelta(days=1), False),
    ],
)
def test_date_apparition(valeur, attendu):
    assert date_apparition_valide(valeur, AUJOURDHUI) is attendu


# UNIT-D02 : valeurs limites
@pytest.mark.parametrize(
    ('format_image', 'taille', 'largeur', 'hauteur', 'valide'),
    [
        ('JPEG', 1000, 300, 300, True),
        ('PNG', 1000, 300, 300, True),
        ('GIF', 1000, 300, 300, False),
        ('JPEG', TAILLE_MAX, 300, 300, True),
        ('JPEG', TAILLE_MAX + 1, 300, 300, False),
        ('JPEG', 1000, COTE_MIN, COTE_MIN, True),
        ('JPEG', 1000, COTE_MIN - 1, 300, False),
        ('JPEG', 1000, 300, COTE_MIN - 1, False),
        ('JPEG', 1000, COTE_MAX, 300, True),
        ('JPEG', 1000, COTE_MAX + 1, 300, False),
    ],
)
def test_controle_image(format_image, taille, largeur, hauteur, valide):
    assert (erreur_image(format_image, taille, largeur, hauteur) is None) is valide


# UNIT-D03 : RM2, valeurs limites autour du seuil
@pytest.mark.parametrize(
    ('score', 'attendu'), [(0.59, True), (0.6, False), (0.61, False), (0.0, True), (1.0, False)]
)
def test_score_sous_le_seuil_est_incertain(score, attendu):
    assert est_incertaine(score, 0.6) is attendu


# UNIT-D04 : RM2, table de décision
@pytest.mark.parametrize(
    ('statut', 'incertaine', 'visible'),
    [
        ('soumise', False, False),
        ('analysee', False, True),
        ('analysee', True, False),
        ('validee', True, True),
        ('cloturee', True, True),
    ],
)
def test_visibilite_du_resultat(statut, incertaine, visible):
    assert resultat_visible(statut, incertaine) is visible


# UNIT-D05 : RM3, seuils propres à chaque type d'image
@pytest.mark.parametrize('type_image', ['dermoscopique', 'smartphone'])
def test_nettete_par_type(type_image):
    seuil = NETTETE_MIN[type_image]

    assert erreur_qualite(seuil, 100, type_image) is None
    assert 'trop floue' in erreur_qualite(seuil - 0.1, 100, type_image)


# UNIT-D06 : RM3, valeurs limites, avec le bon conseil de chaque côté
@pytest.mark.parametrize(
    ('luminosite', 'message'),
    [
        (LUMINOSITE_MIN - 1, 'trop sombre'),
        (LUMINOSITE_MIN, None),
        (LUMINOSITE_MAX, None),
        (LUMINOSITE_MAX + 1, 'surexposée'),
    ],
)
def test_luminosite(luminosite, message):
    erreur = erreur_qualite(100, luminosite, 'smartphone')

    assert erreur is None if message is None else message in erreur


# UNIT-S01 : lignes = praticien, colonnes = modèle
def test_matrice_confusion():
    paires = [('a', 'a', 3), ('b', 'a', 2), ('b', 'b', 1)]

    assert matrice_confusion(paires, ['a', 'b']) == [[3, 0], [2, 1]]


# UNIT-V01 : RM4, valeurs limites du commentaire
@pytest.mark.parametrize(
    ('retenue', 'commentaire', 'refuse'),
    [('mel', '', False), ('nv', '', True), ('nv', '  \n', True), ('nv', 'Bénin.', False)],
)
def test_erreur_validation(retenue, commentaire, refuse):
    assert (erreur_validation(retenue, 'mel', commentaire) is not None) is refuse


# UNIT-S02 : 7 jours comparés aux 7 jours d'avant, sans chevauchement
def test_periode_precedente():
    assert periode_precedente(date(2026, 11, 6), date(2026, 11, 12)) == (
        date(2026, 10, 30),
        date(2026, 11, 5),
    )


# UNIT-L01 : bornes de la marge et de l'entropie
def test_incertitude():
    assert incertitude([1 / 7] * 7) == pytest.approx((0, 1))
    assert incertitude([1, 0, 0, 0, 0, 0, 0]) == pytest.approx((1, 0))


# UNIT-D07 : RM3, la netteté se mesure au centre et à échelle fixe
def test_nettete_d_une_grande_photo():
    def nettete(image):
        tampon = BytesIO()
        image.save(tampon, 'PNG')
        return mesurer(tampon)[0]

    nette = Image.effect_noise((3000, 2000), 40).convert('RGB')

    assert nettete(Image.new('RGB', (3000, 2000), 'gray')) == 0  # aucun contour, aucune bordure
    assert nettete(nette) >= NETTETE_MIN['smartphone']
    # Une mise au point ratée de 6 pixels : invisible sur une vignette, détectée ici.
    assert nettete(nette.filter(ImageFilter.GaussianBlur(6))) < NETTETE_MIN['smartphone']


# TU-RM3-PEAU : équité, une peau très foncée comme très claire est reconnue ; le gris, le bleu non
@pytest.mark.parametrize(
    ('teinte', 'peau'),
    [
        ((233, 196, 170), True),  # type I-II
        ((160, 110, 80), True),  # type III-IV
        ((92, 58, 42), True),  # type V
        ((60, 38, 30), True),  # type VI
        ((140, 140, 140), False),  # gris : document, interface
        ((40, 90, 200), False),  # bleu : capture d'écran
    ],
)
def test_detection_de_peau_selon_la_teinte(teinte, peau):
    tampon = BytesIO()
    Image.new('RGB', (300, 300), teinte).save(tampon, 'PNG')

    assert (erreur_peau(part_de_peau(tampon)) is None) is peau
