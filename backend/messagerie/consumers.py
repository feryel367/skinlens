"""WebSocket temps réel. Le jeton arrive dans le premier message, jamais dans l'URL."""

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.core.exceptions import ValidationError
from django.http import Http404
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError

from accounts import clerk
from accounts.services import utilisateur_depuis_jeton
from analyses.models import Analyse
from messagerie import services

NON_AUTHENTIFIE = 4401


def authentifier(jeton):
    try:
        if clerk.est_jeton_clerk(jeton):
            utilisateur = utilisateur_depuis_jeton(clerk.verifier_jeton(jeton))
        else:
            auth = JWTAuthentication()
            utilisateur = auth.get_user(auth.get_validated_token(jeton))
    except (
        clerk.JetonInvalide,
        clerk.ClerkIndisponible,
        InvalidToken,
        TokenError,
        AuthenticationFailed,
    ):
        return None
    return utilisateur if utilisateur.is_active else None


def a_prevenir_de_l_ecriture(utilisateur, analyse_id):
    """Identifiant invalide, analyse inconnue ou interdite : personne n'est prévenu."""
    try:
        analyse = Analyse.objects.select_related('lesion').get(pk=analyse_id)
        return services.interlocuteurs(analyse, utilisateur)
    except (ValidationError, Analyse.DoesNotExist, Http404):
        return []


class TempsReel(AsyncJsonWebsocketConsumer):
    async def connect(self):
        self.utilisateur = None
        await self.accept()

    async def receive_json(self, contenu, **kwargs):
        if self.utilisateur is None:
            if contenu.get('type') == 'auth':
                self.utilisateur = await database_sync_to_async(authentifier)(
                    str(contenu.get('jeton', ''))
                )
            if self.utilisateur is None:
                await self.close(code=NON_AUTHENTIFIE)
                return
            await self.channel_layer.group_add(
                services.groupe(self.utilisateur.pk), self.channel_name
            )
            await self.send_json({'type': 'pret'})
            return

        if contenu.get('type') == 'ecrit':
            analyse_id = str(contenu.get('analyse', ''))[:36]
            cibles = await database_sync_to_async(a_prevenir_de_l_ecriture)(
                self.utilisateur, analyse_id
            )
            for cible in cibles:
                await self.channel_layer.group_send(
                    services.groupe(cible),
                    {
                        'type': 'evenement',
                        'contenu': {
                            'type': 'ecrit',
                            'analyse': analyse_id,
                            'role': self.utilisateur.role,
                        },
                    },
                )

    async def evenement(self, message):
        await self.send_json(message['contenu'])

    async def disconnect(self, code):
        if self.utilisateur is not None:
            await self.channel_layer.group_discard(
                services.groupe(self.utilisateur.pk), self.channel_name
            )
