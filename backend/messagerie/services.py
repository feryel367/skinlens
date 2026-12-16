"""Messagerie patient-praticien et notifications en direct.

Le patient écrit sur ses analyses ; le praticien chargé répond, ou le premier qui répond.
"""

import asyncio
import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.db.models import Count, OuterRef, Q, Subquery
from django.http import Http404
from django.utils import timezone
from prometheus_client import Counter

from accounts.models import Role, User
from audit.models import Action
from audit.services import tracer
from messagerie.models import Conversation, Message, Notification, Sujet

journal = logging.getLogger(__name__)
APERCU = 80  # caractères du message repris dans la notification
DELAI_DIFFUSION = 1.0  # s : au-delà, on abandonne le direct plutôt que de faire attendre la requête
ECHECS_DIFFUSION = Counter(
    'skinlens_temps_reel_echecs',
    'Événements temps réel non diffusés (Redis lent ou injoignable) : la donnée reste en base',
)


def groupe(utilisateur_id):
    return f'utilisateur-{utilisateur_id}'


def diffuser(destinataires, evenement):
    """Pousse un événement vers les onglets ouverts de chaque destinataire, après la transaction.
    Une panne de Redis ne fait jamais échouer l'action : la donnée est déjà en base."""

    async def publier(couche):
        message = {'type': 'evenement', 'contenu': evenement}
        await asyncio.gather(*(couche.group_send(groupe(d), message) for d in set(destinataires)))

    def envoyer():
        couche = get_channel_layer()
        if couche is None:
            return
        try:
            # Borné : Redis lent ne doit jamais retenir la réponse HTTP de l'utilisateur.
            async_to_sync(asyncio.wait_for)(publier(couche), DELAI_DIFFUSION)
        except Exception as erreur:  # noqa: BLE001 : le temps réel est un plus, jamais un blocage
            ECHECS_DIFFUSION.inc()
            journal.warning('Événement temps réel non diffusé : %r', erreur)

    transaction.on_commit(envoyer)


def notifier(destinataire, sujet, titre, texte, lien):
    notification = Notification.objects.create(
        destinataire=destinataire, sujet=sujet, titre=titre, texte=texte[:300], lien=lien
    )
    diffuser([destinataire.pk], {'type': 'notification', 'notification': en_json(notification)})
    return notification


def en_json(notification):
    return {
        'id': notification.pk,
        'sujet': notification.sujet,
        'titre': notification.titre,
        'texte': notification.texte,
        'lien': notification.lien,
        'cree_le': notification.cree_le.isoformat(),
        'lue': notification.lue_le is not None,
    }


def peut_lire(utilisateur, analyse, conversation=None):
    if utilisateur.role == Role.PATIENT:
        return analyse.lesion.patient_id == utilisateur.pk
    if utilisateur.role != Role.PRATICIEN:
        return False
    responsable = (conversation and conversation.praticien_id) or analyse.praticien_id
    return responsable in (None, utilisateur.pk)


def conversation_de(analyse, utilisateur):
    """La conversation de l'analyse, si l'utilisateur y a droit ; 404 sinon (rien ne fuit)."""
    conversation = Conversation.objects.filter(analyse=analyse).first()
    if not peut_lire(utilisateur, analyse, conversation):
        raise Http404
    return conversation


def destinataires(conversation, auteur):
    """Qui doit être prévenu : le patient, ou le praticien chargé (tous s'il n'y en a pas)."""
    if auteur.role == Role.PRATICIEN:
        return [conversation.analyse.lesion.patient]
    if conversation.praticien:
        return [conversation.praticien]
    return list(User.objects.filter(role=Role.PRATICIEN, is_active=True))


def lien_pour(utilisateur, analyse):
    if utilisateur.role == Role.PRATICIEN:
        return f'/espace/revue/{analyse.pk}'
    return f'/espace/lesions/{analyse.lesion_id}?analyse={analyse.pk}'


def en_message(message):
    return {
        'id': message.pk,
        'analyse': str(message.conversation.analyse_id),
        'auteur': message.auteur_id and str(message.auteur_id),
        'role': message.auteur.role,
        'nom': message.auteur.get_full_name() or message.auteur.email,
        'texte': message.texte,
        'envoye_le': message.envoye_le.isoformat(),
        'lu_le': message.lu_le and message.lu_le.isoformat(),
    }


@transaction.atomic
def envoyer(analyse, auteur, texte):
    conversation = conversation_de(analyse, auteur)
    if conversation is None:
        conversation = Conversation.objects.create(analyse=analyse, praticien=analyse.praticien)
    if auteur.role == Role.PRATICIEN and conversation.praticien is None:
        conversation.praticien = auteur  # le premier praticien qui répond prend la conversation
        conversation.save(update_fields=['praticien'])
    message = Message.objects.create(conversation=conversation, auteur=auteur, texte=texte)
    tracer(auteur, Action.MESSAGE, analyse)

    a_prevenir = destinataires(conversation, auteur)
    nom = auteur.get_full_name() or auteur.email
    for destinataire in a_prevenir:
        notifier(
            destinataire,
            Sujet.MESSAGE,
            f'Nouveau message de {nom}',
            apercu(texte),
            lien_pour(destinataire, analyse),
        )
    diffuser(
        [auteur.pk, *(d.pk for d in a_prevenir)],
        {'type': 'message', 'message': en_message(message)},
    )
    return message


def marquer_lus(analyse, lecteur):
    """Les messages de l'autre partie deviennent « lus » ; l'auteur le voit en direct."""
    conversation = conversation_de(analyse, lecteur)
    if conversation is None:
        return 0
    non_lus = conversation.messages.filter(lu_le__isnull=True).exclude(auteur=lecteur)
    auteurs = set(non_lus.values_list('auteur_id', flat=True))
    lus = non_lus.update(lu_le=timezone.now())
    if lus:
        diffuser(auteurs, {'type': 'lus', 'analyse': str(analyse.pk)})
        lues = Notification.objects.filter(
            destinataire=lecteur,
            sujet=Sujet.MESSAGE,
            lue_le__isnull=True,
            lien=lien_pour(lecteur, analyse),
        ).update(lue_le=timezone.now())
        if lues:  # la cloche du lecteur se met à jour dans tous ses onglets
            diffuser([lecteur.pk], {'type': 'notifications_lues'})
    return lus


def interlocuteurs(analyse, utilisateur):
    """Pour l'indicateur « en train d'écrire » : à qui le signaler."""
    conversation = conversation_de(analyse, utilisateur)
    if conversation is None:
        return [analyse.lesion.patient_id] if utilisateur.role == Role.PRATICIEN else []
    return [d.pk for d in destinataires(conversation, utilisateur)]


def apercu(texte):
    return texte if len(texte) <= APERCU else texte[: APERCU - 1] + '…'


def conversations_de(utilisateur):
    """Boîte de réception : mêmes règles que peut_lire, en une seule requête."""
    if utilisateur.role == Role.PATIENT:
        acces = Q(analyse__lesion__patient=utilisateur)
    elif utilisateur.role == Role.PRATICIEN:
        acces = Q(praticien=utilisateur) | Q(
            Q(analyse__praticien=utilisateur) | Q(analyse__praticien__isnull=True),
            praticien__isnull=True,
        )
    else:
        return []
    dernier = Message.objects.filter(conversation=OuterRef('pk')).order_by('-envoye_le')
    conversations = (
        Conversation.objects.filter(acces)
        .select_related('analyse__lesion__patient', 'analyse__praticien', 'praticien')
        .annotate(
            dernier_texte=Subquery(dernier.values('texte')[:1]),
            dernier_auteur=Subquery(dernier.values('auteur')[:1]),
            dernier_le=Subquery(dernier.values('envoye_le')[:1]),
            non_lus=Count(
                'messages',
                filter=Q(messages__lu_le__isnull=True) & ~Q(messages__auteur=utilisateur),
            ),
        )
        .filter(dernier_le__isnull=False)
        .order_by('-dernier_le')
    )
    return [en_resume(c, utilisateur) for c in conversations[:50]]


def en_resume(conversation, utilisateur):
    analyse = conversation.analyse
    if utilisateur.role == Role.PATIENT:
        praticien = conversation.praticien or analyse.praticien
        interlocuteur = (
            f'Dr {praticien.get_full_name() or praticien.email}' if praticien else 'Équipe médicale'
        )
    else:
        patient = analyse.lesion.patient
        interlocuteur = patient.get_full_name() or patient.email
    return {
        'analyse': str(analyse.pk),
        'interlocuteur': interlocuteur,
        'localisation': analyse.lesion.localisation,
        'lien': lien_pour(utilisateur, analyse),
        'dernier': {
            'texte': apercu(conversation.dernier_texte),
            'le': conversation.dernier_le.isoformat(),
            'de_moi': conversation.dernier_auteur == utilisateur.pk,
        },
        'non_lus': conversation.non_lus,
    }
