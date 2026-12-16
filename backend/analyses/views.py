from django.conf import settings
from django.db.models import Count, OuterRef, ProtectedError, Subquery
from django.db.models.functions import Coalesce
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.filters import OrderingFilter
from rest_framework.generics import (
    GenericAPIView,
    ListAPIView,
    ListCreateAPIView,
    RetrieveAPIView,
    RetrieveDestroyAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.permissions import EstAdmin, EstPatient, EstPraticien
from analyses import lab, mes_donnees, services
from analyses.compte_rendu import compte_rendu
from analyses.domain import STATUTS_VERROUILLES, periode_precedente, resultat_visible
from analyses.exceptions import AnalyseNonValidee, LesionNonVide
from analyses.filtres import FiltresAnalyses, FiltresRevue, FiltresTableau
from analyses.models import Analyse, ClasseLesion, Lesion, VersionModele
from analyses.serializers import (
    AnalyseSerializer,
    ClasseLesionSerializer,
    LesionSerializer,
    RevueSerializer,
    ValidationSerializer,
    VersionModeleSerializer,
)
from analyses.statistiques import statistiques, statistiques_praticien
from audit.models import Action
from audit.services import tracer
from automatisation import evenements
from config.filtres import filtrer


class MesLesions:
    """RM5 : le filtre sur le patient transforme la lésion d'un autre en 404."""

    permission_classes = [EstPatient]
    serializer_class = LesionSerializer

    def get_queryset(self):
        # annotate() fait un GROUP BY qui annule le tri du modèle : on le remet pour la pagination.
        return (
            Lesion.objects.filter(patient=self.request.user)
            .annotate(nombre_analyses=Count('analyses'))
            .order_by('-cree_le')
        )


class LesionsView(MesLesions, ListCreateAPIView):
    def perform_create(self, serializer):
        serializer.save(patient=self.request.user)


class LesionDetailView(MesLesions, RetrieveUpdateDestroyAPIView):
    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as erreur:
            raise LesionNonVide from erreur


def avec_resultat(analyses):
    """Charge le résultat en une fois : pas de requête par ligne (N+1)."""
    return analyses.select_related(
        'classe_predite', 'validation__classe_retenue', 'validation__praticien'
    ).prefetch_related('probabilites__classe')


class AnalysesLesionView(ListCreateAPIView):
    permission_classes = [EstPatient]
    serializer_class = AnalyseSerializer

    def lesion(self):
        return get_object_or_404(Lesion, pk=self.kwargs['pk'], patient=self.request.user)

    def get_queryset(self):
        return avec_resultat(self.lesion().analyses.all())

    def perform_create(self, serializer):
        lesion = self.lesion()
        consentement = services.exiger_consentement(self.request.user)
        analyse = serializer.save(lesion=lesion, consentement=consentement)
        if settings.ORCHESTRATION_N8N:
            # Le parcours continue dans n8n : modèle, affectation, notifications.
            tracer(self.request.user, Action.SOUMISSION, analyse)
            evenements.analyse_soumise(analyse)
            return
        services.analyser(analyse)
        tracer(self.request.user, Action.SOUMISSION, analyse)


class MesAnalyses:
    permission_classes = [EstPatient]
    serializer_class = AnalyseSerializer

    def get_queryset(self):
        return avec_resultat(Analyse.objects.filter(lesion__patient=self.request.user))


class HistoriqueView(MesAnalyses, ListAPIView):
    def get_queryset(self):
        return filtrer(super().get_queryset(), self.request.query_params, FiltresAnalyses)


class AnalyseDetailView(MesAnalyses, RetrieveDestroyAPIView):
    def perform_destroy(self, instance):
        services.supprimer_analyse(instance)
        tracer(self.request.user, Action.SUPPRESSION, instance)


class LectureView(MesAnalyses, GenericAPIView):
    def post(self, request, pk):
        analyse = self.get_object()
        services.prendre_connaissance(analyse)
        tracer(request.user, Action.LECTURE, analyse)
        return Response(self.get_serializer(self.get_object()).data)


class CompteRenduView(MesAnalyses, GenericAPIView):
    def get(self, request, pk):
        analyse = self.get_object()
        if analyse.statut not in STATUTS_VERROUILLES:
            raise AnalyseNonValidee
        tracer(request.user, Action.EXPORT, analyse)
        reponse = HttpResponse(compte_rendu(analyse), content_type='application/pdf')
        reponse['Content-Disposition'] = (
            f'attachment; filename="skinlens-{analyse.cree_le:%Y%m%d}.pdf"'
        )
        return reponse


class AnalyseImageView(GenericAPIView):
    """Chaque sortie de l'image médicale du serveur laisse une trace (RM5)."""

    permission_classes = [EstPatient | EstPraticien]

    def get_queryset(self):
        return services.analyses_visibles(self.request.user)

    def get(self, request, pk):
        analyse = self.get_object()
        tracer(request.user, Action.CONSULTATION, analyse)
        return FileResponse(analyse.image.open('rb'))


class ZoneAnalyseeView(MesAnalyses, GenericAPIView):
    """Zone regardée par le modèle, pour le patient. RM2 : cachée tant que le résultat l'est."""

    def get(self, request, pk):
        analyse = self.get_object()
        if not resultat_visible(analyse.statut, analyse.est_incertaine):
            raise Http404
        carte = analyse.cartes_classes.filter(classe=analyse.classe_predite_id).first()
        if not carte:
            raise Http404
        return FileResponse(carte.image.open('rb'))


class RelancerAnalyseView(MesAnalyses, GenericAPIView):
    def post(self, request, pk):
        services.relancer_analyse(self.get_object())
        return Response(self.get_serializer(self.get_object()).data)


class Revue:
    permission_classes = [EstPraticien]
    serializer_class = RevueSerializer

    def get_queryset(self):
        return avec_resultat(Analyse.objects.select_related('lesion__patient', 'praticien'))


class RevueListeView(Revue, ListAPIView):
    """File d'attente et historique. ?ordering=-est_incertaine,cree_le : incertaines devant."""

    filter_backends = [OrderingFilter]
    ordering_fields = ['cree_le', 'est_incertaine', 'validation__valide_le']
    ordering = ['-cree_le']

    def get_queryset(self):
        analyses = filtrer(super().get_queryset(), self.request.query_params, FiltresRevue)
        if self.request.query_params.get('avis_de') == 'moi':
            analyses = analyses.filter(validation__praticien=self.request.user)
        return analyses


class RevueDetailView(Revue, RetrieveAPIView):
    pass


class CarteView(Revue, GenericAPIView):
    """La carte superposée à l'image, ou avec ?classe=mel la carte transparente d'une classe."""

    def get(self, request, pk):
        analyse = self.get_object()
        code = request.query_params.get('classe')
        if code:
            carte = analyse.cartes_classes.filter(classe__code=code).first()
            fichier = carte.image if carte else None
        else:
            fichier = analyse.carte
        if not fichier:
            raise Http404
        return FileResponse(fichier.open('rb'))


class LabView(Revue, GenericAPIView):
    def get(self, request, pk):
        analyse = self.get_object()
        version = VersionModele.objects.filter(version=analyse.modele).first()
        donnees = VersionModeleSerializer(version).data if version else None
        return Response(lab.rapport_lab(analyse, donnees))


class VueModeleView(Revue, GenericAPIView):
    """L'image après prétraitement : c'est encore l'image du patient, donc tracée (RM5)."""

    def get(self, request, pk):
        analyse = self.get_object()
        tracer(request.user, Action.CONSULTATION, analyse)
        vue, _ = lab.vue_du_modele(analyse)
        return HttpResponse(lab.png(vue), content_type='image/png')


class ActivationsView(Revue, GenericAPIView):
    def get(self, request, pk):
        analyse = self.get_object()
        if not analyse.activations:
            raise Http404
        return FileResponse(analyse.activations.open('rb'))


class ModelesView(ListAPIView):
    """Historique des versions du modèle et leurs métriques d'évaluation."""

    permission_classes = [EstPraticien | EstAdmin]
    serializer_class = VersionModeleSerializer
    pagination_class = None

    def get_queryset(self):
        traitees = (
            Analyse.objects.filter(modele=OuterRef('version'))
            .order_by()
            .values('modele')
            .annotate(n=Count('id'))
            .values('n')
        )
        return VersionModele.objects.annotate(analyses=Coalesce(Subquery(traitees), 0))


class ActiverVersionView(APIView):
    """B11 : l'administrateur met une version en service, ou revient à une précédente."""

    permission_classes = [EstAdmin]

    def post(self, request, version):
        services.activer_version(get_object_or_404(VersionModele, version=version))
        return Response(status=status.HTTP_204_NO_CONTENT)


class ValidationView(Revue, GenericAPIView):
    def post(self, request, pk):
        analyse = self.get_object()
        entree = ValidationSerializer(data=request.data, context={'analyse': analyse})
        entree.is_valid(raise_exception=True)
        avis = entree.validated_data
        services.valider(analyse, request.user, avis['classe'], avis['commentaire'])
        tracer(request.user, Action.VALIDATION, analyse)
        return Response(self.get_serializer(self.get_object()).data, status=status.HTTP_201_CREATED)


class ClassesView(ListAPIView):
    queryset = ClasseLesion.objects.all()
    serializer_class = ClasseLesionSerializer
    pagination_class = None


class StatistiquesView(APIView):
    permission_classes = [EstAdmin]

    def get(self, request):
        filtres = FiltresTableau(data=request.query_params.dict())
        filtres.is_valid(raise_exception=True)
        f = filtres.validated_data
        precedentes = None
        if 'du' in f:
            debut, fin = periode_precedente(f['du'], f.get('au', timezone.localdate()))
            precedentes = Analyse.objects.filter(cree_le__date__range=(debut, fin))
            if 'type_image' in f:
                precedentes = precedentes.filter(type_image=f['type_image'])
        return Response(statistiques(filtres.appliquer(Analyse.objects.all()), precedentes))


class StatistiquesPraticienView(APIView):
    permission_classes = [EstPraticien]

    def get(self, request):
        return Response(statistiques_praticien(request.user, timezone.now()))


def etat_consentement(consentement):
    return {'actif': consentement is not None, 'donne_le': consentement and consentement.donne_le}


class ConsentementView(APIView):
    permission_classes = [EstPatient]

    def get(self, request):
        return Response(etat_consentement(services.consentement_actif(request.user)))

    def post(self, request):
        return Response(etat_consentement(services.donner_consentement(request.user)))

    def delete(self, request):
        services.retirer_consentement(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MesDonneesView(APIView):
    """Droit d'accès : consentements, accès des autres à ses images, et volume de ses données."""

    permission_classes = [EstPatient]

    def get(self, request):
        return Response(mes_donnees.resume(request.user))


class ExportDonneesView(APIView):
    """Droit à la portabilité : l'archive ZIP de toutes ses données et de ses images."""

    permission_classes = [EstPatient]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'export'

    def get(self, request):
        reponse = HttpResponse(mes_donnees.archive(request.user), content_type='application/zip')
        jour = timezone.localdate().isoformat()
        reponse['Content-Disposition'] = f'attachment; filename="skinlens-mes-donnees-{jour}.zip"'
        return reponse


class SuppressionCompteView(APIView):
    """Droit à l'effacement : le patient confirme en retapant son adresse e-mail."""

    permission_classes = [EstPatient]

    def post(self, request):
        confirmation = str(request.data.get('email', '')).strip().lower()
        if confirmation != request.user.email.lower():
            return Response(
                {'email': ["Retapez exactement l'adresse e-mail de votre compte."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        mes_donnees.effacer(request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
