"""API réservée à n8n : un jeton dédié, sans compte utilisateur ni accès aux images."""

import hmac

from django.conf import settings
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from analyses import services as analyses
from analyses.exceptions import (
    AnalyseDejaTraitee,
    AnalyseImpossible,
    AnalyseNonValidable,
    ConsentementRequis,
)
from analyses.models import Analyse
from automatisation import messages, services
from automatisation.messages import nom_praticien
from automatisation.models import TypeNotification

PLANIFIES = {TypeNotification.BLOQUEE, *services.PLANIFIES}


class JetonAutomate(BasePermission):
    """Jeton Bearer de n8n, comparé en temps constant. Sans secret configuré, tout est refusé."""

    def has_permission(self, request, view):
        secret = settings.AUTOMATISATION_SECRET
        recu = request.headers.get('Authorization', '')
        return bool(secret) and hmac.compare_digest(recu.encode(), f'Bearer {secret}'.encode())


class PourAutomate(APIView):
    authentication_classes = []  # le jeton n'est ni un JWT ni une session Clerk
    permission_classes = [JetonAutomate]


class AFaireView(PourAutomate):
    """Sans type : tous les e-mails planifiés à envoyer, pour une seule chaîne d'envoi dans n8n."""

    def get(self, request, type_=None):
        if type_ is None:
            return Response({'elements': services.messages_planifies(timezone.now())})
        if type_ not in PLANIFIES:
            raise Http404
        return Response({'type': type_, 'elements': services.a_faire(type_, timezone.now())})


class Reservation(serializers.Serializer):
    type = serializers.ChoiceField(choices=TypeNotification.choices)
    cle = serializers.CharField(max_length=120)
    destinataires = serializers.ListField(
        child=serializers.EmailField(), allow_empty=False, max_length=200
    )
    sujet = serializers.CharField(max_length=200)


class ReservationView(PourAutomate):
    """201 : à envoyer. 409 : déjà envoyé, n8n s'abstient."""

    def post(self, request):
        donnees = Reservation(data=request.data)
        donnees.is_valid(raise_exception=True)
        if services.reserver(**donnees.validated_data):
            return Response({'envoyer': True}, status=status.HTTP_201_CREATED)
        return Response({'envoyer': False}, status=status.HTTP_409_CONFLICT)


class AnalyseView(PourAutomate):
    """Analyse par le modèle. 200 : faite, 409 : déjà faite, 503 : modèle injoignable."""

    def post(self, request, pk):
        analyse = get_object_or_404(Analyse.objects.select_related('lesion__patient'), pk=pk)
        try:
            analyses.relancer_analyse(analyse)
        except (AnalyseDejaTraitee, ConsentementRequis) as erreur:
            return Response({'detail': str(erreur)}, status=status.HTTP_409_CONFLICT)
        except AnalyseImpossible:
            return Response(
                {'detail': 'Modèle injoignable.'}, status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        return Response({'statut': 'analysee'})


class AffectationView(PourAutomate):
    """Confie l'analyse au praticien le moins chargé et renvoie le message à lui envoyer."""

    def post(self, request, pk):
        analyse = get_object_or_404(Analyse.objects.select_related('lesion'), pk=pk)
        try:
            praticien = analyses.affecter(analyse)
        except AnalyseNonValidable:
            return Response({'detail': 'Avis déjà donné.'}, status=status.HTTP_409_CONFLICT)
        if praticien is None:
            return Response({'detail': 'Aucun praticien actif.'}, status=status.HTTP_409_CONFLICT)
        return Response(
            {**messages.nouvelle_analyse(analyse), 'praticien': nom_praticien(praticien)}
        )
