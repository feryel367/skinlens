import pytest
from django.core.management import CommandError, call_command

from accounts.models import User
from analyses.models import Analyse
from audit.models import Trace

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


# INT-D01 : la démo se crée puis disparaît sans laisser de trace
def test_demo_creee_puis_supprimee(stockage_temporaire, settings):
    settings.DEBUG = True
    call_command('demo', jours=10, stdout=None)
    assert Analyse.objects.filter(modele='simulation').exists()
    assert Trace.objects.exists()

    call_command('demo', supprimer=True, stdout=None)

    assert not User.objects.filter(email__endswith='@demo.skinlens.tn').exists()
    assert not Analyse.objects.exists()
    assert not Trace.objects.exists()
    assert [f for f in stockage_temporaire.rglob('*') if f.is_file()] == []


# INT-D02 : sécurité, pas de comptes à mot de passe public en production
def test_demo_refusee_en_production(settings):
    settings.DEBUG = False

    with pytest.raises(CommandError):
        call_command('demo', jours=1, stdout=None)
    assert not User.objects.exists()


# INT-D03 : les comptes des tests E2E se suppriment avec leurs données
def test_nettoyage_e2e(nouvelle_analyse, stockage_temporaire):
    analyse = nouvelle_analyse()
    analyse.lesion.patient = User.objects.create_user('patient-1@e2e.skinlens.tn', 'x')
    analyse.lesion.save()

    call_command('nettoyer_e2e', stdout=None)

    assert not User.objects.filter(email__endswith='@e2e.skinlens.tn').exists()
    assert not Analyse.objects.exists()
    assert [f for f in stockage_temporaire.rglob('*') if f.is_file()] == []
