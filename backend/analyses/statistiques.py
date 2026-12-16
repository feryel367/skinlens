"""US6.1 : chiffres des tableaux de bord, calculés en base (agrégats SQL, pas de boucle Python)."""

from datetime import timedelta

from django.conf import settings
from django.db.models import Avg, Count, F, Min, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from analyses.domain import matrice_confusion
from analyses.models import Analyse, ClasseLesion, StatutAnalyse, Validation


def chiffres(analyses):
    resultat = analyses.order_by().aggregate(
        total=Count('id'),
        incertaines=Count('id', filter=Q(est_incertaine=True)),
        validees=Count('validation'),
        accords=Count('validation', filter=Q(validation__classe_retenue=F('classe_predite'))),
        delai=Avg(F('validation__valide_le') - F('cree_le')),
    )
    delai = resultat.pop('delai')
    resultat['delai_minutes'] = None if delai is None else round(delai.total_seconds() / 60)
    return resultat


def par_jour(analyses, champ):
    lignes = (
        analyses.order_by()
        .annotate(jour=TruncDate(champ))
        .values_list('jour')
        .annotate(Count('id'))
    )
    return {jour: nombre for jour, nombre in lignes if jour}


def statistiques(analyses, precedentes=None):
    analyses = analyses.order_by()  # sinon le tri du modèle s'invite dans les GROUP BY
    attente = analyses.aggregate(
        attente_incertaines=Count(
            'id', filter=Q(statut=StatutAnalyse.ANALYSEE, est_incertaine=True)
        ),
        attente_depuis=Min('cree_le', filter=Q(statut=StatutAnalyse.ANALYSEE)),
    )
    recues = par_jour(analyses, 'cree_le')
    validees = par_jour(analyses.filter(validation__isnull=False), 'validation__valide_le')
    jours = sorted(recues.keys() | validees.keys())

    par_statut = dict(analyses.values_list('statut').annotate(Count('id')))
    classes = list(ClasseLesion.objects.order_by('code'))
    avec_avis = analyses.filter(validation__isnull=False)
    paires = avec_avis.values_list(
        'validation__classe_retenue__code', 'classe_predite__code'
    ).annotate(Count('id'))
    retenues = dict(avec_avis.values_list('validation__classe_retenue__code').annotate(Count('id')))
    return {
        **chiffres(analyses),
        **attente,
        'precedent': chiffres(precedentes) if precedentes is not None else None,
        'par_statut': {statut: par_statut.get(statut, 0) for statut in StatutAnalyse.values},
        'par_jour': [
            {'jour': j, 'recues': recues.get(j, 0), 'validees': validees.get(j, 0)} for j in jours
        ],
        'par_classe': [
            {
                'code': c.code,
                'libelle': c.libelle,
                'est_maligne': c.est_maligne,
                'nombre': retenues.get(c.code, 0),
            }
            for c in classes
        ],
        'classes': [{'code': c.code, 'libelle': c.libelle} for c in classes],
        'matrice': matrice_confusion(paires, [c.code for c in classes]),
        # Le simulateur du tableau de bord marque le seuil réellement appliqué (RM2).
        'seuil_confiance': settings.SEUIL_CONFIANCE,
    }


def statistiques_praticien(praticien, maintenant):
    """Ce qui aide le praticien à organiser sa journée : la file, son rythme, ses corrections."""
    file = Analyse.objects.filter(statut=StatutAnalyse.ANALYSEE).order_by()
    plus_ancienne = file.order_by('cree_le').values('id', 'cree_le').first()
    semaine = maintenant - timedelta(days=7)
    mes_avis = Validation.objects.filter(praticien=praticien)
    debut_courbe = timezone.localdate(maintenant) - timedelta(days=13)
    arrivees = par_jour(Analyse.objects.filter(cree_le__date__gte=debut_courbe), 'cree_le')
    return {
        **file.aggregate(
            attente=Count('id'),
            attente_incertaines=Count('id', filter=Q(est_incertaine=True)),
            nouvelles_24h=Count('id', filter=Q(cree_le__gte=maintenant - timedelta(hours=24))),
        ),
        'plus_ancienne': plus_ancienne,
        **mes_avis.aggregate(
            avis_7j=Count('id', filter=Q(valide_le__gte=semaine)),
            avis_7j_precedents=Count(
                'id', filter=Q(valide_le__gte=semaine - timedelta(days=7), valide_le__lt=semaine)
            ),
            corrections_7j=Count(
                'id',
                filter=Q(valide_le__gte=semaine) & ~Q(classe_retenue=F('analyse__classe_predite')),
            ),
            avis_total=Count('id'),
            avis_aujourdhui=Count('id', filter=Q(valide_le__date=timezone.localdate(maintenant))),
        ),
        'arrivees': [
            {
                'jour': debut_courbe + timedelta(days=i),
                'nombre': arrivees.get(debut_courbe + timedelta(days=i), 0),
            }
            for i in range(14)
        ],
    }
