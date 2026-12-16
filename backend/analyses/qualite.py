from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat
from pillow_heif import register_heif_opener

register_heif_opener()  # Pillow sait alors ouvrir les photos HEIC des iPhone

LAPLACIEN = ImageFilter.Kernel((3, 3), (0, 1, 0, 1, -4, 1, 0, 1, 0), scale=1, offset=128)
COTE_ECHELLE = 1024  # même échelle de mesure pour toutes les photos, quelle que soit leur taille
FENETRE = 512  # le centre de la photo, là où le patient cadre la lésion

# Formats des téléphones, convertis en JPEG. MPO : JPEG à plusieurs images (Samsung, Pixel, iPhone).
CONVERTIS = {'MPO', 'HEIF', 'WEBP'}


def normaliser(fichier):
    """Renvoie (fichier, format, dimensions) ; une photo de téléphone devient un JPEG droit."""
    image = fichier.image  # déjà ouverte et vérifiée par Pillow
    if image.format not in CONVERTIS:
        return fichier, image.format, image.size
    fichier.seek(0)
    with Image.open(fichier) as source:
        droite = ImageOps.exif_transpose(source).convert('RGB')
    tampon = BytesIO()
    droite.save(tampon, 'JPEG', quality=92)
    return ContentFile(tampon.getvalue()), 'JPEG', droite.size


def mesurer(fichier):
    """Netteté (variance du laplacien au centre, à échelle fixe) et luminosité moyenne."""
    fichier.seek(0)
    with Image.open(fichier) as image:
        gris = image.convert('L')
    facteur = COTE_ECHELLE / min(gris.size)
    if facteur < 1:
        taille = (round(gris.width * facteur), round(gris.height * facteur))
        gris = gris.resize(taille, Image.Resampling.BOX)
    cote = min(FENETRE, *gris.size)
    x, y = (gris.width - cote) // 2, (gris.height - cote) // 2
    contours = gris.crop((x, y, x + cote, y + cote)).filter(LAPLACIEN)
    # Le filtre laisse la bordure intacte : elle ajouterait une variance artificielle.
    nettete = ImageStat.Stat(contours.crop((1, 1, cote - 1, cote - 1))).var[0]
    luminosite = ImageStat.Stat(gris).mean[0]
    fichier.seek(0)
    return nettete, luminosite


COTE_PEAU = 256  # la couleur se juge très bien en petit : la mesure reste rapide
# Zone de chrominance de la peau humaine (Chai et Ngan, 1999). Elle ne dépend que de la teinte
# (Cr, Cb), pas de la clarté (Y) : une peau très foncée comme très claire y tombe.
CR_PEAU = (133, 173)
CB_PEAU = (77, 127)


def part_de_peau(fichier):
    """Part des pixels couleur peau au centre (sans correction d'éclairage)."""
    fichier.seek(0)
    with Image.open(fichier) as image:
        rgb = image.convert('RGB')
    cote = min(rgb.size)
    x, y = (rgb.width - cote) // 2, (rgb.height - cote) // 2
    rgb = rgb.crop((x, y, x + cote, y + cote)).resize((COTE_PEAU, COTE_PEAU), Image.Resampling.BOX)
    _, cb, cr = rgb.convert('YCbCr').split()
    dans = lambda bande, bas, haut: bande.point(lambda v: 255 if bas <= v <= haut else 0)  # noqa: E731
    masque = ImageChops.multiply(dans(cr, *CR_PEAU), dans(cb, *CB_PEAU))
    fichier.seek(0)
    return masque.histogram()[255] / (COTE_PEAU * COTE_PEAU)
