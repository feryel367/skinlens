from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from analyses.models import Analyse
from messagerie import services
from messagerie.models import Notification


class Envoi(serializers.Serializer):
    texte = serializers.CharField(max_length=2000, trim_whitespace=True)


class ConversationView(APIView):
    """GET : les messages de l'analyse. POST : écrire (le patient ou son praticien seulement)."""

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'messages'

    def get_throttles(self):
        # Seul l'envoi est limité : relire une conversation n'est pas du spam.
        return super().get_throttles() if self.request.method == 'POST' else []

    def analyse(self, pk):
        return get_object_or_404(
            Analyse.objects.select_related('lesion__patient', 'praticien'), pk=pk
        )

    def get(self, request, pk):
        analyse = self.analyse(pk)
        conversation = services.conversation_de(analyse, request.user)
        praticien = (conversation and conversation.praticien) or analyse.praticien
        messages = conversation.messages.select_related('auteur') if conversation else []
        return Response(
            {
                'praticien': praticien and (praticien.get_full_name() or praticien.email),
                'patient': analyse.lesion.patient.get_full_name() or analyse.lesion.patient.email,
                'messages': [services.en_message(m) for m in messages],
            }
        )

    def post(self, request, pk):
        envoi = Envoi(data=request.data)
        envoi.is_valid(raise_exception=True)
        message = services.envoyer(self.analyse(pk), request.user, envoi.validated_data['texte'])
        return Response(services.en_message(message), status=status.HTTP_201_CREATED)


class LectureView(APIView):
    def post(self, request, pk):
        analyse = get_object_or_404(Analyse.objects.select_related('lesion'), pk=pk)
        return Response({'lus': services.marquer_lus(analyse, request.user)})


class ConversationsView(APIView):
    """La boîte de réception : un résumé par échange, avec le nombre de messages non lus."""

    def get(self, request):
        return Response(services.conversations_de(request.user))


class NotificationsView(APIView):
    """Les 20 dernières notifications et le nombre de non lues (la pastille de la cloche)."""

    def get(self, request):
        mes = Notification.objects.filter(destinataire=request.user)
        return Response(
            {
                'non_lues': mes.filter(lue_le__isnull=True).count(),
                'results': [services.en_json(n) for n in mes[:20]],
            }
        )


class NotificationsLuesView(APIView):
    """Sans corps : toutes lues. Avec {"ids": [...]} : seulement celles-là."""

    def post(self, request):
        mes = Notification.objects.filter(destinataire=request.user, lue_le__isnull=True)
        ids = request.data.get('ids')
        if isinstance(ids, list):
            mes = mes.filter(pk__in=[i for i in ids if isinstance(i, int)])
        return Response({'lues': mes.update(lue_le=timezone.now())})
