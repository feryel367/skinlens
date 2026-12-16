"""Données de démo, sur des comptes @demo.skinlens.tn.

python manage.py demo [--supprimer]
"""

import random
from datetime import timedelta
from io import BytesIO

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFilter

from accounts.models import Role, User
from analyses import services
from analyses.inference import CLASSES, MODELE_SIMULE, Prediction
from analyses.models import Analyse, ClasseLesion, Lesion, Localisation, StatutAnalyse, Validation
from analyses.qualite import mesurer
from audit.models import Action, Trace

DOMAINE = '@demo.skinlens.tn'
MDP = 'Lentille-derme-42'

PATIENTS = [
    ('Sara', 'Mejri'),
    ('Youssef', 'Gharbi'),
    ('Ines', 'Haddad'),
    ('Mehdi', 'Jaziri'),
    ('Amel', 'Bouazizi'),
    ('Nour', 'Chaabane'),
    ('Rami', 'Ayari'),
    ('Hiba', 'Toumi'),
    ('Walid', 'Sassi'),
    ('Rania', 'Dridi'),
    ('Omar', 'Ferchichi'),
    ('Yasmine', 'Karoui'),
]
PRATICIENS = [('Leila', 'Ben Salah'), ('Karim', 'Trabelsi')]

# Fréquences proches de HAM10000 : les nævus dominent, les mélanomes sont rares.
FREQUENCES = {'nv': 62, 'mel': 12, 'bkl': 11, 'bcc': 6, 'akiec': 4, 'vasc': 3, 'df': 2}
CORRECTIONS = [
    'Réseau pigmentaire régulier, aspect bénin.',
    'Asymétrie et bords irréguliers : exérèse conseillée.',
    'Image peu contrastée, aspect compatible avec une kératose séborrhéique.',
    'Vaisseaux arborescents visibles : carcinome basocellulaire probable.',
]


def image_de_lesion(tirage):
    """Une tache brune sur fond de peau : de quoi rendre les écrans lisibles, rien de plus."""
    peau = tuple(tirage.randint(a, b) for a, b in ((200, 235), (160, 195), (130, 170)))
    image = Image.new('RGB', (320, 320), peau)
    dessin = ImageDraw.Draw(image)
    rayon = tirage.randint(45, 95)
    centre = 160 + tirage.randint(-25, 25)
    teinte = tuple(tirage.randint(a, b) for a, b in ((60, 120), (35, 70), (20, 50)))
    dessin.ellipse(
        (centre - rayon, centre - rayon * 0.8, centre + rayon, centre + rayon * 0.9), fill=teinte
    )
    grain = Image.effect_noise((320, 320), 25).convert('RGB')
    image = Image.blend(image, grain, 0.12).filter(ImageFilter.GaussianBlur(2))
    tampon = BytesIO()
    image.save(tampon, 'JPEG', quality=85)
    return ContentFile(tampon.getvalue(), f'demo-{tirage.getrandbits(48):012x}.jpg')


def probabilites(tirage, verite):
    """Le « modèle » se trompe environ une fois sur cinq, comme un vrai."""
    predite = verite
    if tirage.random() > 0.8:
        predite = tirage.choice([c for c in CLASSES if c != verite])
    score = min(0.97, max(0.32, tirage.gauss(0.74, 0.16)))
    restes = [tirage.random() for _ in range(len(CLASSES) - 1)]
    total = sum(restes)
    autres = iter(r / total * (1 - score) for r in restes)
    return {c: score if c == predite else next(autres) for c in CLASSES}


class Command(BaseCommand):
    help = 'Crée (ou supprime avec --supprimer) un jeu de données de démonstration.'

    def add_arguments(self, parser):
        parser.add_argument('--supprimer', action='store_true')
        parser.add_argument('--jours', type=int, default=60)
        parser.add_argument('--graine', type=int, default=7)

    @transaction.atomic
    def handle(self, *args, supprimer, jours, graine, **options):
        if not settings.DEBUG and not supprimer:
            # Les comptes de démo ont un mot de passe public : jamais en production.
            raise CommandError('Commande réservée au développement (DJANGO_DEBUG=True).')
        retirees = self.supprimer()
        if supprimer:
            self.stdout.write(f'{retirees} analyses de démonstration supprimées.')
            return
        # Faux positif Bandit B311 : données fictives reproductibles, aucun usage de sécurité.
        nombre = self.creer(random.Random(graine), jours)  # nosec B311
        self.stdout.write(self.style.SUCCESS(f'{nombre} analyses créées sur {jours} jours.'))
        self.stdout.write(f'Comptes : *{DOMAINE}, mot de passe {MDP}')
        self.stdout.write(f'Praticien : leila.bensalah{DOMAINE}')

    def supprimer(self):
        return services.supprimer_comptes(User.objects.filter(email__endswith=DOMAINE))

    def compte(self, prenom, nom, role, **champs):
        email = f'{prenom}.{nom}'.lower().replace(' ', '') + DOMAINE
        return User.objects.create_user(
            email, MDP, first_name=prenom, last_name=nom, role=role, **champs
        )

    def creer(self, tirage, jours):
        self.tirage, self.jours, self.maintenant = tirage, jours, timezone.now()
        self.classes = ClasseLesion.objects.in_bulk(field_name='code')
        self.praticiens = [
            self.compte(p, n, Role.PRATICIEN, specialite='Dermatologie') for p, n in PRATICIENS
        ]
        traces = []
        for prenom, nom in PATIENTS:
            patient = self.compte(prenom, nom, Role.PATIENT)
            consentement = services.donner_consentement(patient)
            for _ in range(tirage.randint(1, 3)):
                lesion = Lesion.objects.create(
                    patient=patient,
                    localisation=tirage.choice(Localisation.values),
                    description=tirage.choice(['', 'Tache apparue récemment.', 'Démange un peu.']),
                )
                verite = tirage.choices(list(FREQUENCES), weights=FREQUENCES.values())[0]
                for _ in range(tirage.randint(2, 8)):
                    traces += self.creer_analyse(lesion, consentement, verite)

        for utilisateur, action, analyse, le in traces:
            trace = Trace.objects.create(utilisateur=utilisateur, action=action, analyse=analyse.pk)
            Trace.objects.filter(pk=trace.pk).update(le=le)
        return sum(1 for _, action, _, _ in traces if action == Action.SOUMISSION)

    def creer_analyse(self, lesion, consentement, verite):
        """Une photo de la lésion, à une date passée, puis prédite et parfois revue."""
        tirage, patient = self.tirage, lesion.patient
        age = timedelta(days=tirage.uniform(0, self.jours), hours=tirage.uniform(-4, 4))
        cree_le = self.maintenant - age
        fichier = image_de_lesion(tirage)
        nettete, luminosite = mesurer(fichier)
        analyse = Analyse.objects.create(
            lesion=lesion,
            consentement=consentement,
            image=fichier,
            type_image=tirage.choice(['smartphone', 'smartphone', 'dermoscopique']),
            nettete=nettete,
            luminosite=luminosite,
        )
        traces = [(patient, Action.SOUMISSION, analyse, cree_le)]
        en_panne = age < timedelta(hours=6) and tirage.random() < 0.3  # reste « soumise »
        if not en_panne:
            services.enregistrer_prediction(
                analyse, Prediction(MODELE_SIMULE, probabilites(tirage, verite))
            )
            analyse.refresh_from_db()
            valide_le = cree_le + timedelta(hours=tirage.uniform(0.5, 40))
            # Les plus récentes attendent encore : c'est la file du praticien.
            chance = 0.97 if age.days > 6 else 0.5 if age.days > 1 else 0.1
            if valide_le < self.maintenant and tirage.random() < chance:
                traces += self.valider(
                    tirage, analyse, verite, self.classes, self.praticiens, patient, valide_le
                )
        Analyse.objects.filter(pk=analyse.pk).update(cree_le=cree_le)
        return traces

    def valider(self, tirage, analyse, verite, classes, praticiens, patient, valide_le):
        praticien = tirage.choice(praticiens)
        corrige = analyse.classe_predite.code != verite
        services.valider(
            analyse,
            praticien,
            classes[verite],
            tirage.choice(CORRECTIONS) if corrige else '',
        )
        Validation.objects.filter(analyse=analyse).update(valide_le=valide_le)
        traces = [
            (praticien, Action.CONSULTATION, analyse, valide_le - timedelta(minutes=4)),
            (praticien, Action.VALIDATION, analyse, valide_le),
        ]
        lu_le = valide_le + timedelta(hours=tirage.uniform(1, 30))
        if lu_le < timezone.now() and tirage.random() < 0.85:
            Analyse.objects.filter(pk=analyse.pk).update(statut=StatutAnalyse.CLOTUREE)
            traces.append((patient, Action.LECTURE, analyse, lu_le))
            if tirage.random() < 0.3:
                traces.append((patient, Action.EXPORT, analyse, lu_le + timedelta(minutes=2)))
        return traces
