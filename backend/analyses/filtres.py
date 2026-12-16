from django.db.models import Q
from rest_framework import serializers

from analyses.models import ClasseLesion, StatutAnalyse, TypeImage
from config.filtres import Filtres


class ClasseParCode(serializers.SlugRelatedField):
    """Une classe désignée par son code (« mel »). Un caractère NUL est refusé avant la requête :
    PostgreSQL le rejetterait par une erreur 500 (constat du scan actif OWASP ZAP)."""

    def __init__(self, **options):
        super().__init__(slug_field='code', queryset=ClasseLesion.objects.all(), **options)

    def to_internal_value(self, code):
        if '\x00' in str(code):
            self.fail('does_not_exist', slug_name=self.slug_field, value=code)
        return super().to_internal_value(code)


class FiltresTableau(Filtres):
    type_image = serializers.ChoiceField(TypeImage.choices, required=False)

    champs = {'type_image': 'type_image'}


class FiltresAnalyses(FiltresTableau):
    q = serializers.CharField(required=False, max_length=100)
    statut = serializers.ChoiceField(StatutAnalyse.choices, required=False)
    incertaine = serializers.BooleanField(required=False)

    champs = {**FiltresTableau.champs, 'statut': 'statut', 'incertaine': 'est_incertaine'}
    recherche = ['lesion__description__icontains']


class FiltresRevue(FiltresAnalyses):
    """Le praticien filtre aussi par classe. Pas le patient : le filtre trahirait une
    classe que RM2 lui cache encore."""

    classe = ClasseParCode(required=False)

    recherche = [
        'lesion__description__icontains',
        'lesion__patient__email__icontains',
        'lesion__patient__first_name__icontains',
        'lesion__patient__last_name__icontains',
    ]

    def appliquer(self, analyses):
        analyses = super().appliquer(analyses)
        classe = self.validated_data.get('classe')
        if classe:
            # La classe qui compte : celle du praticien si elle existe, sinon celle du modèle.
            analyses = analyses.filter(
                Q(validation__classe_retenue=classe)
                | Q(validation__isnull=True, classe_predite=classe)
            )
        return analyses
