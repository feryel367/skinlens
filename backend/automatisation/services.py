"""Ce qui reste à faire, à un instant donné : n8n le demande, envoie, puis réserve."""

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Avg, F

from analyses.models import Analyse, StatutAnalyse, Validation
from analyses.services import praticiens_par_charge
from automatisation import messages
from automatisation.models import Notification
from automatisation.models import TypeNotification as T

BLOCAGE = timedelta(minutes=10)
RAPPEL = timedelta(hours=24)
ESCALADE = timedelta(hours=48)
MESSAGE_EN_ATTENTE = timedelta(minutes=15)
SEUIL_DERIVE = 0.8  # accord modèle/praticiens sous lequel on alerte
AVIS_MIN_DERIVE = 10  # en dessous, l'accord n'est pas assez mesuré pour conclure


def en_attente_depuis(duree, maintenant):
    return Analyse.objects.filter(statut=StatutAnalyse.ANALYSEE, cree_le__lte=maintenant - duree)


def mesures_semaine(maintenant):
    debut = maintenant - timedelta(days=7)
    avis = Validation.objects.filter(valide_le__gte=debut)
    validees = avis.count()
    accords = avis.filter(classe_retenue=F('analyse__classe_predite')).count()
    delai = avis.aggregate(m=Avg(F('valide_le') - F('analyse__cree_le')))['m']
    accord = accords / validees if validees else None
    return {
        'recues': Analyse.objects.filter(cree_le__gte=debut).count(),
        'validees': validees,
        'accord': accord,
        'delai_h': None if delai is None else round(delai.total_seconds() / 3600),
        'attente': Analyse.objects.filter(statut=StatutAnalyse.ANALYSEE).count(),
        'hors_delai': en_attente_depuis(ESCALADE, maintenant).count(),
        'derive': validees >= AVIS_MIN_DERIVE and accord < SEUIL_DERIVE,
    }


def candidats(type_, maintenant):
    if type_ == T.BLOQUEE:
        soumises = Analyse.objects.filter(
            statut=StatutAnalyse.SOUMISE, cree_le__lte=maintenant - BLOCAGE
        )
        return [messages.bloquee(a, maintenant) for a in soumises]
    if type_ == T.RAPPEL_24H:
        attente = en_attente_depuis(RAPPEL, maintenant).select_related('praticien')
        return [messages.rappel_24h(a, maintenant) for a in attente]
    if type_ == T.ESCALADE_48H:
        praticiens = list(praticiens_par_charge())
        attente = en_attente_depuis(ESCALADE, maintenant).select_related('praticien')
        return [messages.escalade_48h(a, maintenant, praticiens) for a in attente]
    if type_ == T.MESSAGE_NON_LU:
        return messages_non_lus(maintenant)
    raise ValueError(type_)


def messages_non_lus(maintenant):
    """Un e-mail par série de messages restée non lue 15 min : sans le contenu (RGPD)."""
    from messagerie.models import Message
    from messagerie.services import destinataires

    non_lus = (
        Message.objects.filter(lu_le__isnull=True, envoye_le__lte=maintenant - MESSAGE_EN_ATTENTE)
        .select_related(
            'auteur', 'conversation__analyse__lesion__patient', 'conversation__praticien'
        )
        .order_by('envoye_le')
    )
    premiers = {}
    for message in non_lus:  # le premier non lu de chaque sens identifie la série
        premiers.setdefault((message.conversation_id, message.auteur_id), message)
    return [
        messages.message_non_lu(m, destinataire)
        for m in premiers.values()
        for destinataire in destinataires(m.conversation, m.auteur)
    ]


def a_faire(type_, maintenant):
    """Les messages de ce type pas encore envoyés, et seulement ceux qui ont un destinataire."""
    deja = set(Notification.objects.filter(type=type_).values_list('cle', flat=True))
    return [e for e in candidats(type_, maintenant) if e['cle'] not in deja and e['destinataires']]


# Ce que le workflow planifié envoie, dans l'ordre : rappels, escalades, messages non lus.
PLANIFIES = (T.RAPPEL_24H, T.ESCALADE_48H, T.MESSAGE_NON_LU)


def messages_planifies(maintenant):
    return [e for type_ in PLANIFIES for e in a_faire(type_, maintenant)]


def reserver(type, cle, destinataires, sujet):  # noqa: A002 (nom du champ JSON)
    """Vrai si ce message n'a jamais été réservé : n8n l'envoie. Faux : déjà parti."""
    try:
        with transaction.atomic():
            Notification.objects.create(
                type=type, cle=cle, destinataires=destinataires, sujet=sujet
            )
    except IntegrityError:
        return False
    return True
