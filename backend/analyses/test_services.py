"""Tests des fonctions de services.py non couvertes par test_soumission / test_transitions.

Couvre :
- analyses_visibles (rôle praticien vs patient)
- version_active / activer_version
- fichiers_de / effacer_fichiers
- analyser (succès + MoteurIndisponible)
- relancer_analyse
- praticiens_par_charge / affecter
- supprimer_comptes
"""

import pytest
from django.contrib.auth import get_user_model

from accounts.models import Role
from analyses import inference, services
from analyses.conftest import CERTAIN
from analyses.exceptions import AnalyseDejaTraitee, AnalyseImpossible, ConsentementRequis
from analyses.models import Analyse, StatutAnalyse, VersionModele

User = get_user_model()
pytestmark = [pytest.mark.integration, pytest.mark.django_db]

# analyses_visibles


def test_praticien_voit_toutes_les_analyses(nouvelle_analyse, praticien):
    nouvelle_analyse(CERTAIN)
    assert services.analyses_visibles(praticien).count() == 1


def test_patient_ne_voit_que_ses_analyses(patient, autre_patient, nouvelle_analyse):
    nouvelle_analyse(CERTAIN)
    assert services.analyses_visibles(patient).count() == 1
    assert services.analyses_visibles(autre_patient).count() == 0


# version_active / activer_version


def test_version_active_absente_retourne_none():
    assert services.version_active() is None


def _version(tag, active=False):
    return VersionModele.objects.create(
        version=tag,
        architecture='efficientnet-b0',
        temperature=1.0,
        metriques={},
        active=active,
    )


def test_version_active_retourne_la_version_en_service():
    _version('v1', active=True)
    assert services.version_active() == 'v1'


def test_activer_version_desactive_les_autres():
    v1 = _version('v1', active=True)
    v2 = _version('v2', active=False)

    services.activer_version(v2)

    v1.refresh_from_db()
    v2.refresh_from_db()
    assert not v1.active
    assert v2.active


# fichiers_de / effacer_fichiers


def test_fichiers_de_contient_au_moins_l_image(nouvelle_analyse):
    analyse = nouvelle_analyse(CERTAIN)
    assert len(services.fichiers_de(analyse)) >= 1


def test_effacer_fichiers_vide_le_disque(nouvelle_analyse, stockage_temporaire):
    analyse = nouvelle_analyse(CERTAIN)
    services.effacer_fichiers(analyse)
    assert [p for p in stockage_temporaire.rglob('*') if p.is_file()] == []


# analyser


def _analyse_soumise(patient, lesion, image_fixture):
    """Crée une analyse en état SOUMISE sans passer par le moteur."""
    consentement = services.donner_consentement(patient)
    return Analyse.objects.create(
        lesion=lesion,
        consentement=consentement,
        image=image_fixture(),
        type_image='smartphone',
    )


def test_analyser_retourne_true_et_passe_en_analysee(patient, lesion, image, monkeypatch):
    monkeypatch.setattr(inference, 'predire', lambda *_: inference.Prediction('v1', CERTAIN))
    analyse = _analyse_soumise(patient, lesion, image)

    assert services.analyser(analyse) is True
    analyse.refresh_from_db()
    assert analyse.statut == StatutAnalyse.ANALYSEE


def test_analyser_retourne_false_si_moteur_indisponible(patient, lesion, image, monkeypatch):
    def indisponible(*_):
        raise inference.MoteurIndisponible()

    monkeypatch.setattr(inference, 'predire', indisponible)
    analyse = _analyse_soumise(patient, lesion, image)

    assert services.analyser(analyse) is False
    analyse.refresh_from_db()
    assert analyse.statut == StatutAnalyse.SOUMISE


# relancer_analyse


def test_relancer_analyse_sur_analyse_deja_traitee_leve_exception(nouvelle_analyse):
    analyse = nouvelle_analyse(CERTAIN)  # déjà ANALYSEE
    with pytest.raises(AnalyseDejaTraitee):
        services.relancer_analyse(analyse)


def test_relancer_sans_consentement_leve_exception(patient, lesion, image, monkeypatch):
    monkeypatch.setattr(inference, 'predire', lambda *_: inference.Prediction('v1', CERTAIN))
    analyse = _analyse_soumise(patient, lesion, image)
    Analyse.objects.filter(pk=analyse.pk).update(statut=StatutAnalyse.SOUMISE)
    analyse.refresh_from_db()
    services.retirer_consentement(patient)

    with pytest.raises(ConsentementRequis):
        services.relancer_analyse(analyse)


def test_relancer_moteur_indisponible_leve_exception(patient, lesion, image, monkeypatch):
    def indisponible(*_):
        raise inference.MoteurIndisponible()

    monkeypatch.setattr(inference, 'predire', indisponible)
    analyse = _analyse_soumise(patient, lesion, image)
    Analyse.objects.filter(pk=analyse.pk).update(statut=StatutAnalyse.SOUMISE)
    analyse.refresh_from_db()

    with pytest.raises(AnalyseImpossible):
        services.relancer_analyse(analyse)


# praticiens_par_charge / affecter


def test_praticiens_par_charge_du_moins_au_plus_charge(nouvelle_analyse, praticien):
    User.objects.create_user('dr2@exemple.tn', 'pwd', role=Role.PRATICIEN)
    analyse = nouvelle_analyse(CERTAIN)
    Analyse.objects.filter(pk=analyse.pk).update(praticien=praticien)

    ordre = list(services.praticiens_par_charge().values_list('email', flat=True))
    assert ordre.index('dr2@exemple.tn') < ordre.index('dr@exemple.tn')


def test_affecter_prend_le_praticien_le_moins_charge(nouvelle_analyse, praticien):
    analyse = nouvelle_analyse(CERTAIN)
    resultat = services.affecter(analyse)

    assert resultat == praticien
    analyse.refresh_from_db()
    assert analyse.praticien == praticien


def test_affecter_sans_praticien_disponible_retourne_none(nouvelle_analyse):
    User.objects.filter(role=Role.PRATICIEN).delete()
    analyse = nouvelle_analyse(CERTAIN)

    assert services.affecter(analyse) is None


def test_affecter_praticien_explicite(nouvelle_analyse, praticien):
    p2 = User.objects.create_user('dr2@exemple.tn', 'pwd', role=Role.PRATICIEN)
    analyse = nouvelle_analyse(CERTAIN)

    services.affecter(analyse, praticien=p2)
    analyse.refresh_from_db()

    assert analyse.praticien == p2


# supprimer_comptes


def test_supprimer_comptes_efface_analyses_et_retourne_le_nombre(patient, nouvelle_analyse):
    nouvelle_analyse(CERTAIN)
    nombre = services.supprimer_comptes(User.objects.filter(pk=patient.pk))

    assert nombre == 1
    assert not Analyse.objects.exists()
    assert not User.objects.filter(pk=patient.pk).exists()
