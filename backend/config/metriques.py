"""Métriques Prometheus de l'activité, lues en base à chaque collecte."""

import hmac

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_safe
from prometheus_client import CONTENT_TYPE_LATEST, REGISTRY, generate_latest
from prometheus_client.core import GaugeMetricFamily

NOMS = [
    ('skinlens_analyses', ['statut']),
    ('skinlens_file_attente', []),
    ('skinlens_file_hors_delai', []),
    ('skinlens_file_incertaines', []),
    ('skinlens_analyses_recues_7j', []),
    ('skinlens_avis_7j', []),
    ('skinlens_accord_modele_praticiens_7j', []),
    ('skinlens_delai_avis_heures_7j', []),
    ('skinlens_notifications', ['type']),
    ('skinlens_modele_en_service', ['version']),
    ('skinlens_messages', ['auteur']),
    ('skinlens_notifications_non_lues', []),
]


class MetriquesMetier:
    def describe(self):
        """Les noms seuls, sans requête : appelé à l'enregistrement, base pas encore prête."""
        for nom, etiquettes in NOMS:
            yield GaugeMetricFamily(nom, nom, labels=etiquettes)

    def collect(self):
        # Import tardif : les modèles ne sont prêts qu'après le chargement des applications.
        from django.db.models import Count

        from analyses.models import Analyse, StatutAnalyse, VersionModele
        from automatisation.models import Notification
        from automatisation.services import mesures_semaine
        from messagerie.models import Message
        from messagerie.models import Notification as NotificationApp

        maintenant = timezone.now()
        par_statut = dict(Analyse.objects.order_by().values_list('statut').annotate(n=Count('id')))
        statuts = GaugeMetricFamily('skinlens_analyses', 'Analyses par statut', labels=['statut'])
        for statut in StatutAnalyse.values:
            statuts.add_metric([statut], par_statut.get(statut, 0))
        yield statuts

        semaine = mesures_semaine(maintenant)
        yield GaugeMetricFamily(
            'skinlens_file_attente',
            "Analyses qui attendent l'avis d'un praticien",
            value=semaine['attente'],
        )
        yield GaugeMetricFamily(
            'skinlens_file_hors_delai',
            'Analyses sans avis depuis plus de 48 h',
            value=semaine['hors_delai'],
        )
        yield GaugeMetricFamily(
            'skinlens_file_incertaines',
            'Analyses incertaines en attente',
            value=Analyse.objects.filter(
                statut=StatutAnalyse.ANALYSEE, est_incertaine=True
            ).count(),
        )
        yield GaugeMetricFamily(
            'skinlens_analyses_recues_7j', 'Analyses reçues sur 7 jours', value=semaine['recues']
        )
        yield GaugeMetricFamily(
            'skinlens_avis_7j',
            'Avis rendus par les praticiens sur 7 jours',
            value=semaine['validees'],
        )
        if semaine['accord'] is not None:
            yield GaugeMetricFamily(
                'skinlens_accord_modele_praticiens_7j',
                'Part des avis qui confirment le modèle, sur 7 jours (0 à 1)',
                value=semaine['accord'],
            )
        if semaine['delai_h'] is not None:
            yield GaugeMetricFamily(
                'skinlens_delai_avis_heures_7j',
                "Délai moyen d'avis sur 7 jours, en heures",
                value=semaine['delai_h'],
            )

        notifications = GaugeMetricFamily(
            'skinlens_notifications', 'Messages envoyés par n8n, par type', labels=['type']
        )
        for type_, n in Notification.objects.order_by().values_list('type').annotate(n=Count('id')):
            notifications.add_metric([type_], n)
        yield notifications

        echanges = GaugeMetricFamily(
            'skinlens_messages', 'Messages échangés, par rôle de l’auteur', labels=['auteur']
        )
        for role, n in (
            Message.objects.order_by().values_list('auteur__role').annotate(n=Count('id'))
        ):
            echanges.add_metric([role], n)
        yield echanges
        yield GaugeMetricFamily(
            'skinlens_notifications_non_lues',
            'Notifications pas encore lues dans l’application',
            value=NotificationApp.objects.filter(lue_le__isnull=True).count(),
        )

        modele = GaugeMetricFamily(
            'skinlens_modele_en_service', 'Version du modèle en service', labels=['version']
        )
        for version in VersionModele.objects.filter(active=True).values_list('version', flat=True):
            modele.add_metric([version], 1)
        yield modele


def enregistrer():
    try:
        REGISTRY.register(MetriquesMetier())
    except ValueError:  # déjà enregistré (rechargement automatique du serveur de dév)
        pass


@require_safe
def metriques(request):
    """Réservé à Prometheus : jeton Bearer dédié ; sans jeton configuré, tout est refusé."""
    jeton = settings.METRIQUES_JETON
    recu = request.headers.get('Authorization', '')
    if not (jeton and hmac.compare_digest(recu.encode(), f'Bearer {jeton}'.encode())):
        return JsonResponse({'detail': 'Accès refusé.'}, status=403)
    return HttpResponse(generate_latest(REGISTRY), content_type=CONTENT_TYPE_LATEST)
