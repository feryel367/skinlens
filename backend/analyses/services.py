import time

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from accounts.models import Role, User
from analyses import inference
from analyses.domain import STATUTS_VERROUILLES, est_incertaine
from analyses.exceptions import (
    AnalyseDejaTraitee,
    AnalyseImpossible,
    AnalyseNonValidable,
    AnalyseNonValidee,
    AnalyseVerrouillee,
    ConsentementRequis,
)
from analyses.models import (
    Analyse,
    CarteClasse,
    ClasseLesion,
    Consentement,
    Probabilite,
    StatutAnalyse,
    Validation,
    VersionModele,
)
from audit.models import Trace
from automatisation import evenements
from messagerie import services as messagerie
from messagerie.models import Sujet


def analyses_visibles(utilisateur):
    """RM5 : le patient ne voit que les siennes, le praticien celles qu'il revoit."""
    if utilisateur.role == Role.PRATICIEN:
        return Analyse.objects.all()
    return Analyse.objects.filter(lesion__patient=utilisateur)


def consentement_actif(patient):
    return Consentement.objects.filter(patient=patient, retire_le__isnull=True).first()


def donner_consentement(patient):
    return Consentement.objects.get_or_create(patient=patient, retire_le=None)[0]


def retirer_consentement(patient):
    Consentement.objects.filter(patient=patient, retire_le__isnull=True).update(
        retire_le=timezone.now()
    )


def exiger_consentement(patient):
    """RM1 : aucune image sans consentement actif."""
    consentement = consentement_actif(patient)
    if consentement is None:
        raise ConsentementRequis
    return consentement


def version_active():
    return VersionModele.objects.filter(active=True).values_list('version', flat=True).first()


@transaction.atomic
def activer_version(version):
    """Mettre une version en service, ou revenir à une précédente (retour arrière)."""
    VersionModele.objects.filter(active=True).update(active=False)
    VersionModele.objects.filter(pk=version.pk).update(active=True)


def fichiers_de(analyse):
    cartes = [carte.image for carte in analyse.cartes_classes.all()]
    return [f for f in (analyse.image, analyse.carte, analyse.activations, *cartes) if f]


def effacer_fichiers(analyse):
    for fichier in fichiers_de(analyse):
        fichier.delete(save=False)


def analyser(analyse):
    """Si le moteur est en panne, l'analyse reste « soumise » et pourra être relancée."""
    with analyse.image.open('rb') as fichier:
        contenu = fichier.read()
    debut = time.perf_counter()
    try:
        prediction = inference.predire(contenu, analyse.type_image, version_active())
    except inference.MoteurIndisponible:
        return False
    # Durée vue par l'application : réseau compris quand le modèle est un service distant.
    duree_ms = round((time.perf_counter() - debut) * 1000)
    # Image atypique : gardée et envoyée au praticien, jamais supprimée.
    enregistrer_prediction(analyse, prediction, duree_ms)
    return True


@transaction.atomic
def enregistrer_prediction(analyse, prediction, duree_ms=None):
    # Le verrou empêche deux relances simultanées d'écrire deux résultats.
    soumise = Analyse.objects.select_for_update().filter(
        pk=analyse.pk, statut=StatutAnalyse.SOUMISE
    )
    if not soumise.exists():
        return

    classes = ClasseLesion.objects.in_bulk(field_name='code')
    Probabilite.objects.bulk_create(
        Probabilite(analyse=analyse, classe=classes[code], valeur=valeur)
        for code, valeur in prediction.probabilites.items()
    )
    retenue = prediction.classe_retenue
    analyse.classe_predite = classes[retenue]
    # Un mélanome retenu sous le seuil de confiance reste incertain : avis du praticien (RM2).
    analyse.score = prediction.probabilites[retenue]
    analyse.image_atypique = prediction.hors_domaine
    analyse.est_incertaine = prediction.hors_domaine or est_incertaine(
        analyse.score, settings.SEUIL_CONFIANCE
    )
    analyse.modele = prediction.modele
    analyse.duree_inference_ms = duree_ms
    analyse.statut = StatutAnalyse.ANALYSEE
    if prediction.carte:
        analyse.carte.save(f'{analyse.pk}.png', ContentFile(prediction.carte), save=False)
    if prediction.activations:
        analyse.activations.save(
            f'{analyse.pk}.png', ContentFile(prediction.activations), save=False
        )
    for code, png in prediction.cartes.items():
        carte = CarteClasse(analyse=analyse, classe=classes[code])
        carte.image.save(f'{analyse.pk}-{code}.png', ContentFile(png), save=False)
        carte.save()
    analyse.save()
    evenements.analyse_analysee(analyse)


def relancer_analyse(analyse):
    exiger_consentement(analyse.lesion.patient)
    if analyse.statut != StatutAnalyse.SOUMISE:
        raise AnalyseDejaTraitee
    if not analyser(analyse):
        raise AnalyseImpossible


def supprimer_analyse(analyse):
    """Le filtre sur le statut rend la vérification et la suppression indissociables."""
    fichiers = fichiers_de(analyse)  # avant : la cascade efface aussi les cartes par classe
    supprimees, _ = (
        Analyse.objects.filter(pk=analyse.pk).exclude(statut__in=STATUTS_VERROUILLES).delete()
    )
    if not supprimees:
        raise AnalyseVerrouillee
    for fichier in fichiers:
        fichier.delete(save=False)


def changer_statut(analyse, avant, apres):
    """UPDATE conditionnel : de deux requêtes simultanées, une seule trouve encore « avant »."""
    return Analyse.objects.filter(pk=analyse.pk, statut=avant).update(statut=apres) == 1


@transaction.atomic
def valider(analyse, praticien, classe_retenue, commentaire):
    """RM4 : une analyse analysée est validée une seule fois, par un praticien."""
    if not changer_statut(analyse, StatutAnalyse.ANALYSEE, StatutAnalyse.VALIDEE):
        raise AnalyseNonValidable
    Validation.objects.create(
        analyse=analyse,
        praticien=praticien,
        classe_retenue=classe_retenue,
        commentaire=commentaire,
    )
    evenements.analyse_validee(analyse)
    # Dans l'application, sans le diagnostic dans la notification : il se lit sur la page.
    messagerie.notifier(
        analyse.lesion.patient,
        Sujet.AVIS,
        'Un praticien a donné son avis',
        f'Votre image du {timezone.localtime(analyse.cree_le):%d/%m/%Y} a été examinée.',
        f'/espace/lesions/{analyse.lesion_id}?analyse={analyse.pk}',
    )


def praticiens_par_charge():
    """Praticiens actifs, du moins chargé au plus chargé (analyses qui attendent leur avis)."""
    return (
        User.objects.filter(role=Role.PRATICIEN, is_active=True)
        .annotate(
            charge=Count(
                'analyses_affectees',
                filter=Q(analyses_affectees__statut=StatutAnalyse.ANALYSEE),
            )
        )
        .order_by('charge', 'email')
    )


def affecter(analyse, praticien=None):
    """Confie l'avis à un praticien : celui choisi, sinon le moins chargé. None si aucun."""
    praticien = praticien or praticiens_par_charge().first()
    if praticien is None:
        return None
    attente = Analyse.objects.filter(pk=analyse.pk, statut=StatutAnalyse.ANALYSEE)
    if not attente.update(praticien=praticien, affectee_le=timezone.now()):
        raise AnalyseNonValidable  # déjà validée : plus rien à affecter
    analyse.refresh_from_db()
    priorite = ' (prioritaire)' if analyse.est_incertaine else ''
    messagerie.notifier(
        praticien,
        Sujet.AFFECTATION,
        f'Analyse confiée{priorite}',
        f'Une analyse reçue le {timezone.localtime(analyse.cree_le):%d/%m/%Y} attend votre avis.',
        f'/espace/revue/{analyse.pk}',
    )
    return praticien


def prendre_connaissance(analyse):
    """Le patient a lu le résultat validé : l'analyse est clôturée, plus rien ne bouge."""
    lues = Analyse.objects.filter(pk=analyse.pk, statut__in=STATUTS_VERROUILLES)
    if not lues.update(statut=StatutAnalyse.CLOTUREE):  # relire n'est pas une erreur
        raise AnalyseNonValidee


@transaction.atomic
def supprimer_comptes(comptes):
    """Comptes de démonstration ou de test : supprimés avec leurs analyses, images et traces."""
    analyses = Analyse.objects.filter(lesion__patient__in=comptes)
    fichiers = [f for a in analyses for f in fichiers_de(a)]
    nombre = analyses.count()  # delete() compterait aussi les lignes supprimées en cascade
    Trace.objects.filter(Q(utilisateur__in=comptes) | Q(analyse__in=analyses.values('pk'))).delete()
    analyses.delete()
    comptes.delete()
    for fichier in fichiers:
        fichier.delete(save=False)
    return nombre
