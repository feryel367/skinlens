import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

VERSION_CONSENTEMENT = '2026-11'


class Localisation(models.TextChoices):
    VISAGE = 'visage', 'Visage'
    CUIR_CHEVELU = 'cuir_chevelu', 'Cuir chevelu'
    COU = 'cou', 'Cou'
    THORAX = 'thorax', 'Thorax'
    ABDOMEN = 'abdomen', 'Abdomen'
    DOS = 'dos', 'Dos'
    BRAS = 'bras', 'Bras'
    MAIN = 'main', 'Main'
    JAMBE = 'jambe', 'Jambe'
    PIED = 'pied', 'Pied'
    AUTRE = 'autre', 'Autre'


class TypeImage(models.TextChoices):
    DERMOSCOPIQUE = 'dermoscopique', 'Dermoscopique'
    SMARTPHONE = 'smartphone', 'Smartphone'


class StatutAnalyse(models.TextChoices):
    SOUMISE = 'soumise', 'Soumise'
    ANALYSEE = 'analysee', 'Analysée'
    VALIDEE = 'validee', 'Validée'
    CLOTUREE = 'cloturee', 'Clôturée'


class Lesion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='lesions'
    )
    localisation = models.CharField(max_length=20, choices=Localisation.choices)
    description = models.TextField(max_length=1000, blank=True)
    date_apparition = models.DateField(null=True, blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'lésion'
        verbose_name_plural = 'lésions'
        ordering = ['-cree_le']
        indexes = [models.Index(fields=['patient', '-cree_le'])]

    def __str__(self):
        return f'{self.get_localisation_display()} ({self.patient})'


class Consentement(models.Model):
    """Une ligne par consentement donné : la preuve RGPD reste après un retrait."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='consentements'
    )
    version = models.CharField(max_length=10, default=VERSION_CONSENTEMENT)
    donne_le = models.DateTimeField(auto_now_add=True)
    retire_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'consentement'
        verbose_name_plural = 'consentements'
        constraints = [
            models.UniqueConstraint(
                fields=['patient'],
                condition=Q(retire_le__isnull=True),
                name='un_seul_consentement_actif',
            )
        ]

    def __str__(self):
        return f'{self.patient} - {self.donne_le:%Y-%m-%d %H:%M}'


class ClasseLesion(models.Model):
    code = models.CharField(max_length=10, unique=True)
    libelle = models.CharField(max_length=80)
    est_maligne = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'classe de lésion'
        verbose_name_plural = 'classes de lésion'
        ordering = ['libelle']

    def __str__(self):
        return self.libelle


class Analyse(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # PROTECT : une analyse médicale ne disparaît jamais par effet de bord.
    lesion = models.ForeignKey(Lesion, on_delete=models.PROTECT, related_name='analyses')
    consentement = models.ForeignKey(
        Consentement, on_delete=models.PROTECT, related_name='analyses'
    )
    image = models.ImageField(upload_to='analyses/')
    type_image = models.CharField(max_length=15, choices=TypeImage.choices)
    statut = models.CharField(
        max_length=10, choices=StatutAnalyse.choices, default=StatutAnalyse.SOUMISE
    )
    classes = models.ManyToManyField(ClasseLesion, through='Probabilite', related_name='+')
    classe_predite = models.ForeignKey(
        ClasseLesion, on_delete=models.PROTECT, null=True, blank=True, related_name='+'
    )
    score = models.FloatField(null=True, blank=True)
    est_incertaine = models.BooleanField(default=False)
    modele = models.CharField(max_length=40, blank=True)
    carte = models.ImageField(upload_to='cartes/', blank=True)
    activations = models.ImageField(upload_to='activations/', blank=True)
    # Mesures du contrôle qualité (RM3) et durée de l'appel au modèle : affichées dans le Lab IA.
    nettete = models.FloatField(null=True, blank=True)
    luminosite = models.FloatField(null=True, blank=True)
    part_peau = models.FloatField(null=True, blank=True)
    # Le modèle ne reconnaît pas l'image (score d'énergie élevé) : elle n'est plus supprimée, elle
    # part chez le praticien comme une analyse incertaine, avec ce signalement.
    image_atypique = models.BooleanField(default=False)
    duree_inference_ms = models.PositiveIntegerField(null=True, blank=True)
    # Praticien chargé de l'avis : choisi par le workflow (le moins chargé) ou par l'administrateur.
    praticien = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='analyses_affectees',
    )
    affectee_le = models.DateTimeField(null=True, blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'analyse'
        verbose_name_plural = 'analyses'
        ordering = ['-cree_le']
        indexes = [
            models.Index(fields=['lesion', '-cree_le']),
            models.Index(fields=['statut', 'cree_le']),  # file d'attente du praticien
        ]

    def __str__(self):
        return f'{self.get_type_image_display()} - {self.get_statut_display()}'


class Validation(models.Model):
    """RM4 : l'avis du praticien. OneToOne : une analyse n'est validée qu'une fois."""

    analyse = models.OneToOneField(Analyse, on_delete=models.CASCADE, related_name='validation')
    praticien = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='validations'
    )
    classe_retenue = models.ForeignKey(ClasseLesion, on_delete=models.PROTECT, related_name='+')
    commentaire = models.TextField(max_length=2000, blank=True)
    valide_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'avis du praticien'
        verbose_name_plural = 'avis des praticiens'

    def __str__(self):
        return f'{self.classe_retenue} par {self.praticien}'


class Probabilite(models.Model):
    analyse = models.ForeignKey(Analyse, on_delete=models.CASCADE, related_name='probabilites')
    classe = models.ForeignKey(ClasseLesion, on_delete=models.PROTECT, related_name='+')
    valeur = models.FloatField()

    class Meta:
        ordering = ['-valeur']
        constraints = [
            models.UniqueConstraint(fields=['analyse', 'classe'], name='une_probabilite_par_classe')
        ]

    def __str__(self):
        return f'{self.classe} : {self.valeur:.2f}'


class VersionModele(models.Model):
    """Versions du modèle, importées depuis le rapport d'entraînement."""

    version = models.CharField(max_length=40, unique=True)
    architecture = models.CharField(max_length=40)
    temperature = models.FloatField()
    metriques = models.JSONField()  # rapport.json complet : test par domaine, latence, taille
    notes = models.CharField(max_length=200, blank=True)
    importe_le = models.DateTimeField(auto_now_add=True)
    # La version à laquelle l'application envoie les images ; une seule à la fois.
    active = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'version du modèle'
        verbose_name_plural = 'versions du modèle'
        ordering = ['-active', '-importe_le']
        constraints = [
            models.UniqueConstraint(
                fields=['active'], condition=Q(active=True), name='une_seule_version_active'
            )
        ]

    def __str__(self):
        return f'{self.version} ({self.architecture})'


class CarteClasse(models.Model):
    """Carte d'attention transparente d'une classe : le praticien compare les explications
    des classes les plus probables (« pourquoi mélanome », « pourquoi nævus »)."""

    analyse = models.ForeignKey(Analyse, on_delete=models.CASCADE, related_name='cartes_classes')
    classe = models.ForeignKey(ClasseLesion, on_delete=models.PROTECT, related_name='+')
    image = models.ImageField(upload_to='cartes/')

    class Meta:
        verbose_name = 'carte par classe'
        verbose_name_plural = 'cartes par classe'
        constraints = [
            models.UniqueConstraint(fields=['analyse', 'classe'], name='une_carte_par_classe')
        ]

    def __str__(self):
        return f'{self.classe.code} ({self.analyse_id})'
