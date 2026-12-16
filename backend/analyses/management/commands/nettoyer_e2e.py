"""Supprime les comptes @e2e.skinlens.tn et leurs données.

python manage.py nettoyer_e2e
"""

from django.core.management.base import BaseCommand

from accounts.models import User
from analyses.services import supprimer_comptes

DOMAINE = '@e2e.skinlens.tn'


class Command(BaseCommand):
    help = 'Supprime les comptes @e2e.skinlens.tn, leurs analyses, images et traces.'

    def handle(self, *args, **options):
        nombre = supprimer_comptes(User.objects.filter(email__endswith=DOMAINE))
        self.stdout.write(f'{nombre} analyses de test supprimées.')
