"""US5.3 : compte rendu PDF d'une analyse validée, à remettre au médecin traitant."""

from datetime import datetime
from io import BytesIO

from django.utils import timezone
from PIL import Image as ImagePil
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from analyses.inference import MODELE_SIMULE

STYLES = getSampleStyleSheet()
LARGEUR_IMAGE = 6 * cm


def date(valeur):
    if valeur is None:
        return 'Non renseignée'
    if isinstance(valeur, datetime):
        valeur = timezone.localtime(valeur)
    return valeur.strftime('%d/%m/%Y')


def photo(analyse):
    """Image réduite et réencodée : les métadonnées EXIF (lieu, appareil) ne passent pas."""
    with analyse.image.open('rb') as fichier, ImagePil.open(fichier) as image:
        image = image.convert('RGB')
        image.thumbnail((800, 800))
        tampon = BytesIO()
        image.save(tampon, 'JPEG', quality=85)
        largeur, hauteur = image.size
    tampon.seek(0)
    return Image(tampon, LARGEUR_IMAGE, LARGEUR_IMAGE * hauteur / largeur)


def tableau(lignes):
    table = Table(lignes, colWidths=[5 * cm, 11 * cm], hAlign='LEFT')
    table.setStyle(
        TableStyle(
            [
                ('TEXTCOLOR', (0, 0), (0, -1), colors.grey),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('LINEBELOW', (0, 0), (-1, -1), 0.25, colors.lightgrey),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def texte(contenu):
    return Paragraph(contenu.replace('&', '&amp;').replace('<', '&lt;'), STYLES['BodyText'])


def compte_rendu(analyse):
    lesion, validation = analyse.lesion, analyse.validation
    patient = lesion.patient
    praticien = validation.praticien
    titre, section = STYLES['Title'], STYLES['Heading2']

    contenu = [
        Paragraph("SkinLens · Compte rendu d'analyse", titre),
        tableau(
            [
                ['Patient', patient.get_full_name() or patient.email],
                ['Lésion', lesion.get_localisation_display()],
                ["Date d'apparition", date(lesion.date_apparition)],
                [
                    'Image',
                    f'{analyse.get_type_image_display()}, soumise le {date(analyse.cree_le)}',
                ],
            ]
        ),
        Spacer(0, 0.5 * cm),
        photo(analyse),
        Paragraph('Avis du praticien', section),
        tableau(
            [
                ['Classe retenue', validation.classe_retenue.libelle],
                ['Commentaire', texte(validation.commentaire or 'Aucun')],
                ['Praticien', praticien.get_full_name() or praticien.email],
                ['Validé le', date(validation.valide_le)],
            ]
        ),
        Paragraph('Résultat du modèle', section),
        tableau(
            [
                ['Classe prédite', analyse.classe_predite.libelle],
                ['Confiance', f'{analyse.score:.0%}'],
                ['Modèle', analyse.modele],
            ]
        ),
    ]
    if analyse.modele == MODELE_SIMULE:
        contenu.append(texte('Moteur simulé : ce résultat n’a aucune valeur médicale.'))
    contenu += [
        Spacer(0, 0.8 * cm),
        texte(
            'Aide au triage : ce document ne constitue pas un diagnostic. '
            f'Édité le {date(timezone.now())}.'
        ),
    ]

    tampon = BytesIO()
    document = SimpleDocTemplate(
        tampon, pagesize=A4, title="Compte rendu d'analyse", author='SkinLens'
    )
    document.build(contenu)
    return tampon.getvalue()
