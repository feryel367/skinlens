from django.contrib import admin

from analyses.models import (
    Analyse,
    CarteClasse,
    ClasseLesion,
    Consentement,
    Lesion,
    Validation,
    VersionModele,
)


@admin.register(ClasseLesion)
class ClasseLesionAdmin(admin.ModelAdmin):
    list_display = ['code', 'libelle', 'est_maligne']
    list_filter = ['est_maligne']


@admin.register(Lesion)
class LesionAdmin(admin.ModelAdmin):
    list_display = ['patient', 'localisation', 'date_apparition', 'cree_le']
    list_filter = ['localisation']
    search_fields = ['patient__email']


@admin.register(Consentement)
class ConsentementAdmin(admin.ModelAdmin):
    list_display = ['patient', 'version', 'donne_le', 'retire_le']
    search_fields = ['patient__email']
    readonly_fields = ['patient', 'version', 'donne_le', 'retire_le']  # preuve RGPD

    def has_add_permission(self, request):
        return False


@admin.register(Analyse)
class AnalyseAdmin(admin.ModelAdmin):
    list_display = ['lesion', 'type_image', 'statut', 'cree_le']
    list_filter = ['type_image', 'statut']
    exclude = ['image', 'carte', 'activations']  # images médicales : jamais affichées ici

    def has_add_permission(self, request):
        return False


@admin.register(Validation)
class ValidationAdmin(admin.ModelAdmin):
    list_display = ['analyse', 'praticien', 'classe_retenue', 'valide_le']
    list_filter = ['classe_retenue']
    readonly_fields = ['analyse', 'praticien', 'classe_retenue', 'commentaire', 'valide_le']

    def has_add_permission(self, request):
        return False


@admin.register(VersionModele)
class VersionModeleAdmin(admin.ModelAdmin):
    """Métriques issues du rapport d'entraînement : lecture seule (voir importer_modele)."""

    list_display = ['version', 'architecture', 'temperature', 'importe_le']
    readonly_fields = ['version', 'architecture', 'temperature', 'metriques', 'importe_le']

    def has_add_permission(self, request):
        return False


@admin.register(CarteClasse)
class CarteClasseAdmin(admin.ModelAdmin):
    """Cartes produites par le modèle : lecture seule."""

    list_display = ['analyse', 'classe']
    readonly_fields = ['analyse', 'classe', 'image']
