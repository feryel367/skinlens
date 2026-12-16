import uuid

from django.utils import timezone
from rest_framework import serializers

from analyses.domain import (
    date_apparition_valide,
    erreur_image,
    erreur_peau,
    erreur_qualite,
    erreur_validation,
    resultat_visible,
)
from analyses.filtres import ClasseParCode
from analyses.models import Analyse, ClasseLesion, Lesion, Validation, VersionModele
from analyses.qualite import mesurer, normaliser, part_de_peau


class LesionSerializer(serializers.ModelSerializer):
    nombre_analyses = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Lesion
        fields = [
            'id',
            'localisation',
            'description',
            'date_apparition',
            'nombre_analyses',
            'cree_le',
        ]
        read_only_fields = ['id', 'cree_le']

    def validate_date_apparition(self, date):
        if not date_apparition_valide(date, timezone.localdate()):
            raise serializers.ValidationError('La date ne peut pas être dans le futur.')
        return date


class AnalyseSerializer(serializers.ModelSerializer):
    # write_only : le chemin du fichier sur le serveur ne sort jamais de l'API.
    image = serializers.ImageField(write_only=True)
    resultat = serializers.SerializerMethodField()
    validation = serializers.SerializerMethodField()

    class Meta:
        model = Analyse
        fields = [
            'id',
            'lesion',
            'type_image',
            'statut',
            'est_incertaine',
            'modele',
            'resultat',
            'validation',
            'image',
            'cree_le',
        ]
        read_only_fields = ['id', 'lesion', 'statut', 'est_incertaine', 'modele', 'cree_le']

    def validate_image(self, fichier):
        fichier, format_image, dimensions = normaliser(fichier)
        erreur = erreur_image(format_image, fichier.size, *dimensions)
        if erreur:
            raise serializers.ValidationError(erreur)
        # Le nom envoyé par le client n'est jamais réutilisé.
        fichier.name = f'{uuid.uuid4().hex}.{format_image.lower()}'
        return fichier

    def validate(self, donnees):
        nettete, luminosite = mesurer(donnees['image'])
        peau = part_de_peau(donnees['image'])
        erreur = erreur_qualite(nettete, luminosite, donnees['type_image']) or erreur_peau(peau)
        if erreur:
            raise serializers.ValidationError({'image': [erreur]})
        return {**donnees, 'nettete': nettete, 'luminosite': luminosite, 'part_peau': peau}

    def get_resultat(self, analyse):
        """RM2 : classe, score et probabilités sont masqués ensemble, sinon ils se déduisent."""
        if not resultat_visible(analyse.statut, analyse.est_incertaine):
            return None
        return resultat_du_modele(analyse)

    def get_validation(self, analyse):
        return avis(analyse)


def classe(classe_lesion):
    return {
        'code': classe_lesion.code,
        'libelle': classe_lesion.libelle,
        'est_maligne': classe_lesion.est_maligne,
    }


def resultat_du_modele(analyse):
    return {
        'classe': classe(analyse.classe_predite),
        'score': analyse.score,
        'probabilites': [
            {'classe': p.classe.libelle, 'valeur': p.valeur} for p in analyse.probabilites.all()
        ],
    }


def avis(analyse):
    try:
        validation = analyse.validation
    except Validation.DoesNotExist:
        return None
    return {
        'classe': classe(validation.classe_retenue),
        'est_correction': validation.classe_retenue_id != analyse.classe_predite_id,
        'commentaire': validation.commentaire,
        'praticien': validation.praticien.get_full_name() or validation.praticien.email,
        'valide_le': validation.valide_le,
    }


class ClasseLesionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClasseLesion
        fields = ['code', 'libelle', 'est_maligne']


class LesionRevueSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesion
        fields = ['id', 'localisation', 'description', 'date_apparition']


class RevueSerializer(serializers.ModelSerializer):
    """Vue du praticien : le résultat du modèle est toujours visible, même incertain."""

    patient = serializers.SerializerMethodField()
    lesion = LesionRevueSerializer(read_only=True)
    resultat = serializers.SerializerMethodField()
    validation = serializers.SerializerMethodField()
    a_carte = serializers.SerializerMethodField()
    affectee_a = serializers.SerializerMethodField()

    class Meta:
        model = Analyse
        fields = [
            'id',
            'patient',
            'lesion',
            'type_image',
            'statut',
            'est_incertaine',
            'image_atypique',
            'modele',
            'resultat',
            'validation',
            'a_carte',
            'affectee_a',
            'cree_le',
        ]

    def get_patient(self, analyse):
        patient = analyse.lesion.patient
        return patient.get_full_name() or patient.email

    def get_resultat(self, analyse):
        return resultat_du_modele(analyse) if analyse.classe_predite else None

    def get_validation(self, analyse):
        return avis(analyse)

    def get_a_carte(self, analyse):
        return bool(analyse.carte)

    def get_affectee_a(self, analyse):
        """« moi » si confiée à celui qui consulte, sinon son nom ; None si personne."""
        praticien = analyse.praticien
        if praticien is None:
            return None
        if praticien == self.context['request'].user:
            return 'moi'
        return praticien.get_full_name() or praticien.email


class ValidationSerializer(serializers.Serializer):
    classe = ClasseParCode()
    commentaire = serializers.CharField(
        max_length=2000, required=False, default='', allow_blank=True
    )

    def validate(self, donnees):
        predite = self.context['analyse'].classe_predite
        erreur = erreur_validation(donnees['classe'], predite, donnees['commentaire'])
        if erreur:
            raise serializers.ValidationError({'commentaire': [erreur]})
        return donnees


class VersionModeleSerializer(serializers.ModelSerializer):
    analyses = serializers.IntegerField(read_only=True)

    class Meta:
        model = VersionModele
        fields = [
            'version',
            'active',
            'architecture',
            'temperature',
            'metriques',
            'notes',
            'importe_le',
            'analyses',
        ]
