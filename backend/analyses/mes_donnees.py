"""Droits RGPD du patient : accès, export, effacement.

À l'effacement, le compte est anonymisé, pas supprimé : le journal d'audit garde ses traces.
"""

import io
import json
import uuid
import zipfile
from pathlib import Path

from django.contrib.auth.hashers import make_password
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.utils import timezone

from accounts.models import Role
from analyses.models import Analyse, Consentement, Lesion, StatutAnalyse
from analyses.services import fichiers_de
from audit.models import Action, Trace
from audit.services import tracer
from messagerie.models import Message, Notification

AVIS_VISIBLES = (StatutAnalyse.VALIDEE, StatutAnalyse.CLOTUREE)
ACCES_MAX = 50


def nom(utilisateur):
    if utilisateur.role == Role.PRATICIEN:
        return f'Dr {utilisateur.get_full_name() or utilisateur.email}'
    if utilisateur.role == Role.ADMIN:
        return 'Administrateur de la plateforme'
    return utilisateur.get_full_name() or utilisateur.email


def consentements(patient):
    return [
        {'version': c.version, 'donne_le': c.donne_le, 'retire_le': c.retire_le}
        for c in Consentement.objects.filter(patient=patient).order_by('-donne_le')
    ]


def acces(patient):
    """Qui a vu ou traité ses analyses : tout ce que le journal d'audit a noté, sauf lui-même."""
    analyses = dict(
        Analyse.objects.filter(lesion__patient=patient).values_list('pk', 'lesion__localisation')
    )
    traces = (
        Trace.objects.filter(analyse__in=analyses)
        .exclude(utilisateur=patient)
        .select_related('utilisateur')[:ACCES_MAX]
    )
    return [
        {
            'qui': nom(t.utilisateur),
            'action': t.get_action_display(),
            'localisation': analyses[t.analyse],
            'le': t.le,
        }
        for t in traces
    ]


def resume(patient):
    return {
        'consentements': consentements(patient),
        'acces': acces(patient),
        'lesions': Lesion.objects.filter(patient=patient).count(),
        'analyses': Analyse.objects.filter(lesion__patient=patient).count(),
        'messages': Message.objects.filter(conversation__analyse__lesion__patient=patient).count(),
    }


def en_analyse(analyse):
    contenu = {
        'id': str(analyse.pk),
        'envoyee_le': analyse.cree_le,
        'type_image': analyse.get_type_image_display(),
        'statut': analyse.get_statut_display(),
        'image': f'images/{analyse.pk}{Path(analyse.image.name).suffix}',
    }
    # Même règle que l'application : le résultat n'est montré qu'après l'avis du praticien.
    validation = getattr(analyse, 'validation', None)
    if analyse.statut in AVIS_VISIBLES and validation:
        contenu['avis_du_praticien'] = {
            'diagnostic': validation.classe_retenue.libelle,
            'commentaire': validation.commentaire,
            'rendu_le': validation.valide_le,
            'par': nom(validation.praticien),
        }
    conversation = getattr(analyse, 'conversation', None)
    if conversation:
        contenu['messages'] = [
            {'de': nom(m.auteur), 'texte': m.texte, 'envoye_le': m.envoye_le}
            for m in conversation.messages.select_related('auteur')
        ]
    return contenu


def archive(patient):
    """L'archive de portabilité : donnees.json et les images, telles qu'envoyées."""
    lesions = Lesion.objects.filter(patient=patient).prefetch_related(
        'analyses__validation__classe_retenue',
        'analyses__validation__praticien',
        'analyses__conversation',
    )
    donnees = {
        'export_le': timezone.now(),
        'profil': {
            'email': patient.email,
            'prenom': patient.first_name,
            'nom': patient.last_name,
            'inscrit_le': patient.date_joined,
        },
        'consentements': consentements(patient),
        'lesions': [
            {
                'localisation': lesion.get_localisation_display(),
                'description': lesion.description,
                'date_apparition': lesion.date_apparition,
                'analyses': [en_analyse(a) for a in lesion.analyses.all()],
            }
            for lesion in lesions
        ],
        'acces_a_mes_images': acces(patient),
    }
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, 'w', zipfile.ZIP_DEFLATED) as zip_:
        zip_.writestr(
            'donnees.json', json.dumps(donnees, ensure_ascii=False, indent=2, cls=DjangoJSONEncoder)
        )
        for lesion in lesions:
            for analyse in lesion.analyses.all():
                with analyse.image.open('rb') as image:
                    zip_.writestr(
                        f'images/{analyse.pk}{Path(analyse.image.name).suffix}', image.read()
                    )
    return tampon.getvalue()


@transaction.atomic
def effacer(patient):
    """Droit à l'effacement. Chaque analyse supprimée est tracée (RM5), puis le compte anonymisé."""
    analyses = list(Analyse.objects.filter(lesion__patient=patient))
    fichiers = [f for a in analyses for f in fichiers_de(a)]
    for analyse in analyses:
        tracer(patient, Action.SUPPRESSION, analyse)
    # La cascade emporte avis, probabilités, cartes, conversations et messages.
    Analyse.objects.filter(pk__in=[a.pk for a in analyses]).delete()
    Lesion.objects.filter(patient=patient).delete()
    Notification.objects.filter(destinataire=patient).delete()
    Consentement.objects.filter(patient=patient, retire_le__isnull=True).update(
        retire_le=timezone.now()
    )

    patient.email = f'supprime-{uuid.uuid4().hex[:12]}@anonyme.invalid'
    patient.first_name = patient.last_name = ''
    patient.clerk_id = None
    patient.password = make_password(None)
    patient.is_active = False
    patient.save()
    # Les fichiers ne partent qu'une fois la base validée : pas d'image orpheline d'une erreur.
    transaction.on_commit(lambda: [f.delete(save=False) for f in fichiers])
    return len(analyses)
