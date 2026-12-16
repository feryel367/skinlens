"""Importe une version du modèle produite par ml/entrainer.py.

python manage.py importer_modele chemin/vers/artefacts [--notes "..."]
"""

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from analyses import services
from analyses.models import VersionModele


class Command(BaseCommand):
    help = "Importe meta.json et rapport.json d'un entraînement dans l'historique des modèles."

    def add_arguments(self, parser):
        parser.add_argument('dossier', type=Path)
        parser.add_argument('--notes', default='')
        parser.add_argument(
            '--activer', action='store_true', help='mettre cette version en service'
        )

    def handle(self, *args, dossier, notes, activer, **options):
        try:
            meta = json.loads((dossier / 'meta.json').read_text(encoding='utf-8'))
            rapport = json.loads((dossier / 'rapport.json').read_text(encoding='utf-8'))
        except (OSError, ValueError) as erreur:
            raise CommandError(f'Lecture impossible : {erreur}') from erreur
        if meta['version'] != rapport['version']:
            raise CommandError('meta.json et rapport.json ne viennent pas du même entraînement.')

        version, cree = VersionModele.objects.update_or_create(
            version=meta['version'],
            defaults={
                'architecture': rapport.get('architecture', 'efficientnet_b0'),
                'temperature': meta['temperature'],
                'metriques': rapport,
                'notes': notes,
            },
        )
        if activer or not VersionModele.objects.filter(active=True).exists():
            services.activer_version(version)
        action = 'importée' if cree else 'mise à jour'
        etat = ' et mise en service' if VersionModele.objects.get(pk=version.pk).active else ''
        self.stdout.write(self.style.SUCCESS(f'Version {version.version} {action}{etat}.'))
