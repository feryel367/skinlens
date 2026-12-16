from datetime import timedelta

import pytest
from django.conf import settings
from django.utils import timezone

from accounts.models import Role, User
from analyses import services
from analyses.conftest import CERTAIN, DOUTEUX
from analyses.models import Analyse, Lesion, StatutAnalyse
from audit.models import Action, Trace

pytestmark = [pytest.mark.api, pytest.mark.django_db]

REVUE = '/api/revue/analyses/'


def valider(client, analyse, classe='mel', commentaire=''):
    return client.post(
        f'{REVUE}{analyse.pk}/validation/', {'classe': classe, 'commentaire': commentaire}
    )


@pytest.fixture
def dr(praticien, client_de):
    return client_de(praticien)


# API-V01 : US4.1, les incertaines d'abord puis les plus anciennes
def test_file_attente_incertaines_en_tete(dr, nouvelle_analyse):
    ancienne = nouvelle_analyse(CERTAIN)
    incertaine = nouvelle_analyse(DOUTEUX)
    nouvelle_analyse(CERTAIN)

    corps = dr.get(f'{REVUE}?statut=analysee&ordering=-est_incertaine,cree_le').json()

    ordre = [ligne['id'] for ligne in corps['results']]
    assert ordre[:2] == [str(incertaine.pk), str(ancienne.pk)]


# API-V02 : RM2 ne cache rien au praticien
def test_praticien_voit_le_resultat_incertain(dr, nouvelle_analyse):
    analyse = nouvelle_analyse(DOUTEUX)

    corps = dr.get(f'{REVUE}{analyse.pk}/').json()

    assert corps['resultat']['classe']['code'] == 'mel'
    assert corps['patient'] == 'sara@exemple.tn'


# API-V03 : seul un praticien revoit
@pytest.mark.parametrize('qui', ['patient', 'admin'])
def test_revue_interdite_aux_autres_roles(qui, request, client_de, nouvelle_analyse):
    analyse = nouvelle_analyse()
    client = client_de(request.getfixturevalue(qui))

    assert client.get(REVUE).status_code == 403
    assert valider(client, analyse).status_code == 403


# API-V04 : US4.2, confirmer
def test_confirmation(dr, nouvelle_analyse, praticien):
    analyse = nouvelle_analyse()

    reponse = valider(dr, analyse)

    assert reponse.status_code == 201
    assert reponse.json()['statut'] == StatutAnalyse.VALIDEE
    assert reponse.json()['validation']['est_correction'] is False
    assert analyse.validation.praticien == praticien


# API-V05 : RM4, corriger sans justifier est refusé
def test_correction_sans_commentaire_refusee(dr, nouvelle_analyse):
    analyse = nouvelle_analyse()

    reponse = valider(dr, analyse, classe='nv', commentaire='   ')

    assert reponse.status_code == 400
    assert 'commentaire' in reponse.json()
    analyse.refresh_from_db()
    assert analyse.statut == StatutAnalyse.ANALYSEE


# API-V06 : US4.2, corriger avec un commentaire
def test_correction_avec_commentaire(dr, nouvelle_analyse):
    analyse = nouvelle_analyse()

    corps = valider(dr, analyse, classe='nv', commentaire='Réseau pigmentaire régulier.').json()

    assert corps['validation']['classe']['code'] == 'nv'
    assert corps['validation']['est_correction'] is True


# API-V07 : RM4, une seule validation
def test_deuxieme_validation_refusee(dr, nouvelle_analyse):
    analyse = nouvelle_analyse()
    valider(dr, analyse)

    reponse = valider(dr, analyse, classe='nv', commentaire='Je change d’avis.')

    assert reponse.status_code == 409
    assert Analyse.objects.get(pk=analyse.pk).validation.classe_retenue.code == 'mel'


# API-V08 : rien à valider sans résultat du modèle
def test_analyse_soumise_non_validable(dr, nouvelle_analyse):
    analyse = nouvelle_analyse()
    Analyse.objects.filter(pk=analyse.pk).update(statut=StatutAnalyse.SOUMISE)

    assert valider(dr, analyse).status_code == 409


# API-V09 : classe inconnue
def test_classe_inconnue_refusee(dr, nouvelle_analyse):
    assert valider(dr, nouvelle_analyse(), classe='xyz').status_code == 400


# API-V10 : US4.3, le patient voit l'avis, puis clôture en le lisant
def test_patient_lit_et_cloture(dr, client_de, patient, nouvelle_analyse):
    analyse = nouvelle_analyse(DOUTEUX)
    valider(dr, analyse, classe='nv', commentaire='Bénin.')
    client = client_de(patient)

    corps = client.get(f'/api/analyses/{analyse.pk}/').json()
    assert corps['validation']['commentaire'] == 'Bénin.'
    assert corps['resultat'] is not None  # RM2 : visible une fois validée

    assert client.post(f'/api/analyses/{analyse.pk}/lecture/').json()['statut'] == 'cloturee'
    assert client.post(f'/api/analyses/{analyse.pk}/lecture/').status_code == 200


# API-V11 : pas de clôture avant la validation
def test_lecture_avant_validation_refusee(client_de, patient, nouvelle_analyse):
    analyse = nouvelle_analyse()

    assert client_de(patient).post(f'/api/analyses/{analyse.pk}/lecture/').status_code == 409


# API-V12 : RM4, clôturée = figée
def test_analyse_cloturee_figee(dr, client_de, patient, nouvelle_analyse):
    analyse = nouvelle_analyse()
    valider(dr, analyse)
    client = client_de(patient)
    client.post(f'/api/analyses/{analyse.pk}/lecture/')

    assert valider(dr, analyse).status_code == 409
    assert client.delete(f'/api/analyses/{analyse.pk}/').status_code == 409


# API-V13 : le praticien voit l'image, un autre patient non (RM5)
def test_acces_image(dr, client_de, autre_patient, nouvelle_analyse):
    analyse = nouvelle_analyse()
    url = f'/api/analyses/{analyse.pk}/image/'

    assert dr.get(url).status_code == 200
    assert client_de(autre_patient).get(url).status_code == 404


# API-V14 : la carte d'attention est réservée au praticien
def test_carte(dr, client_de, patient, nouvelle_analyse):
    url = f'{REVUE}{nouvelle_analyse().pk}/carte/'

    assert dr.get(url).status_code == 404  # le modèle n'en a pas produit
    assert client_de(patient).get(url).status_code == 403


# API-AU01 : RM5, chaque sortie de l'image est tracée
def test_consultation_tracee(dr, praticien, nouvelle_analyse):
    analyse = nouvelle_analyse()

    dr.get(f'/api/analyses/{analyse.pk}/image/')

    trace = Trace.objects.get(action=Action.CONSULTATION)
    assert (trace.utilisateur, trace.analyse) == (praticien, analyse.pk)


# API-AU02 : RM5, la trace survit à la suppression de l'analyse
def test_trace_survit_a_la_suppression(client_de, patient, nouvelle_analyse):
    analyse = nouvelle_analyse()

    client_de(patient).delete(f'/api/analyses/{analyse.pk}/')

    assert not Analyse.objects.exists()
    assert Trace.objects.filter(action=Action.SUPPRESSION, analyse=analyse.pk).exists()


# API-AU03 : la validation est imputable
def test_validation_tracee(dr, nouvelle_analyse):
    analyse = nouvelle_analyse()

    valider(dr, analyse)

    assert Trace.objects.filter(action=Action.VALIDATION, analyse=analyse.pk).count() == 1


# API-H01 : US5.2, filtre par statut
def test_historique_filtre_statut(dr, client_de, patient, nouvelle_analyse):
    valider(dr, nouvelle_analyse())
    nouvelle_analyse()

    corps = client_de(patient).get('/api/analyses/?statut=validee').json()

    assert corps['count'] == 1


# API-H02 : valeurs limites des filtres
@pytest.mark.parametrize(
    'parametres',
    ['statut=perdue', 'du=2026-13-01', 'du=2026-11-10&au=2026-11-01', 'incertaine=peut-etre'],
)
def test_historique_filtre_invalide(client_de, patient, parametres):
    assert client_de(patient).get(f'/api/analyses/?{parametres}').status_code == 400


# API-H03 : RM2, le patient ne peut pas filtrer par classe (le filtre trahirait la classe cachée)
def test_patient_ne_filtre_pas_par_classe(client_de, patient, nouvelle_analyse):
    nouvelle_analyse(DOUTEUX)
    client = client_de(patient)

    melanomes = client.get('/api/analyses/?classe=mel').json()['count']
    naevus = client.get('/api/analyses/?classe=nv').json()['count']

    assert melanomes == naevus == 1


# API-H04 : le praticien cherche un patient
def test_recherche_par_patient(dr, autre_patient, nouvelle_analyse):
    nouvelle_analyse()
    nouvelle_analyse(lesion=Lesion.objects.create(patient=autre_patient, localisation='bras'))

    corps = dr.get(f'{REVUE}?q=lina').json()

    assert corps['count'] == 1
    assert corps['results'][0]['patient'] == 'lina@exemple.tn'


# API-H05 : après correction, c'est la classe du praticien qui compte
def test_filtre_classe_retenue(dr, nouvelle_analyse):
    valider(dr, nouvelle_analyse(), classe='nv', commentaire='Bénin.')

    assert dr.get(f'{REVUE}?classe=nv').json()['count'] == 1
    assert dr.get(f'{REVUE}?classe=mel').json()['count'] == 0


# API-PDF01 : US5.3, PDF d'une analyse validée, et tracé
def test_compte_rendu_pdf(dr, client_de, patient, nouvelle_analyse):
    analyse = nouvelle_analyse()
    valider(dr, analyse, classe='nv', commentaire='Bénin <b>sans</b> risque & stable.')

    reponse = client_de(patient).get(f'/api/analyses/{analyse.pk}/pdf/')

    assert reponse.status_code == 200
    assert reponse['Content-Type'] == 'application/pdf'
    assert reponse.content.startswith(b'%PDF')
    assert Trace.objects.filter(action=Action.EXPORT, analyse=analyse.pk).exists()


# API-PDF02 : pas de compte rendu sans avis du praticien
def test_compte_rendu_avant_validation_refuse(client_de, patient, nouvelle_analyse):
    url = f'/api/analyses/{nouvelle_analyse().pk}/pdf/'

    assert client_de(patient).get(url).status_code == 409


# API-S01 : US6.1, chiffres et matrice construits sur les avis des praticiens
def test_statistiques(dr, client_de, admin, nouvelle_analyse):
    valider(dr, nouvelle_analyse())  # accord : mel / mel
    valider(dr, nouvelle_analyse(), classe='nv', commentaire='Bénin.')  # correction
    nouvelle_analyse(DOUTEUX)

    corps = client_de(admin).get('/api/statistiques/').json()

    assert (corps['total'], corps['incertaines'], corps['validees'], corps['accords']) == (
        3,
        1,
        2,
        1,
    )
    assert corps['par_statut'] == {'soumise': 0, 'analysee': 1, 'validee': 2, 'cloturee': 0}
    codes = [c['code'] for c in corps['classes']]
    mel, nv = codes.index('mel'), codes.index('nv')
    assert corps['matrice'][mel][mel] == 1
    assert corps['matrice'][nv][mel] == 1  # retenue nv, prédite mel
    assert sum(map(sum, corps['matrice'])) == 2
    assert corps['precedent'] is None  # sans période, rien à comparer
    assert sum(j['recues'] for j in corps['par_jour']) == 3
    assert sum(j['validees'] for j in corps['par_jour']) == 2
    assert corps['seuil_confiance'] == settings.SEUIL_CONFIANCE  # repère du simulateur


# API-S02 : filtre du tableau de bord
def test_statistiques_par_type(client_de, admin, nouvelle_analyse):
    nouvelle_analyse(type_image='dermoscopique')
    nouvelle_analyse()

    corps = client_de(admin).get('/api/statistiques/?type_image=dermoscopique').json()

    assert corps['total'] == 1


# API-S03 : statistiques réservées à l'administrateur
def test_statistiques_interdites_au_praticien(dr):
    assert dr.get('/api/statistiques/').status_code == 403


# API-AU04 : US6.2, le journal se filtre par utilisateur et par action
def test_journal(dr, client_de, admin, nouvelle_analyse):
    analyse = nouvelle_analyse()
    valider(dr, analyse)
    client = client_de(admin)

    corps = client.get('/api/journal/?q=dr@&action=validation').json()

    assert corps['count'] == 1
    assert corps['results'][0]['utilisateur'] == 'dr@exemple.tn'
    assert corps['results'][0]['analyse'] == str(analyse.pk)
    assert client.get('/api/journal/?action=effacement').status_code == 400
    assert dr.get('/api/journal/').status_code == 403


# API-V15 : « mes avis » ne montre que les validations du praticien connecté
def test_mes_avis(dr, client_de, nouvelle_analyse):
    autre = client_de(User.objects.create_user('dr2@exemple.tn', 'x', role=Role.PRATICIEN))
    valider(dr, nouvelle_analyse())
    valider(autre, nouvelle_analyse())

    corps = dr.get(f'{REVUE}?avis_de=moi&ordering=-validation__valide_le').json()

    assert corps['count'] == 1
    assert corps['results'][0]['validation']['praticien'] == 'dr@exemple.tn'


# API-S04 : la période précédente sert de comparaison
def test_statistiques_periode_precedente(client_de, admin, nouvelle_analyse):
    ancienne = nouvelle_analyse()
    Analyse.objects.filter(pk=ancienne.pk).update(cree_le=timezone.now() - timedelta(days=10))
    nouvelle_analyse()
    du = (timezone.localdate() - timedelta(days=6)).isoformat()

    corps = client_de(admin).get(f'/api/statistiques/?du={du}').json()

    assert corps['total'] == 1
    assert corps['precedent']['total'] == 1


# API-S05 : tableau de bord du praticien
def test_statistiques_praticien(dr, nouvelle_analyse):
    valider(dr, nouvelle_analyse(), classe='nv', commentaire='Bénin.')
    nouvelle_analyse(DOUTEUX)

    corps = dr.get('/api/revue/statistiques/').json()

    assert (corps['attente'], corps['attente_incertaines'], corps['nouvelles_24h']) == (1, 1, 1)
    assert (corps['avis_7j'], corps['corrections_7j'], corps['avis_total']) == (1, 1, 1)
    assert corps['avis_aujourdhui'] == 1
    assert len(corps['arrivees']) == 14
    assert corps['arrivees'][-1]['nombre'] == 2


# API-SEC03 : un caractère NUL dans un code de classe donne 400, jamais 500 (constat ZAP actif)
def test_caractere_nul_dans_la_classe(dr, nouvelle_analyse):
    analyse = nouvelle_analyse(CERTAIN)

    assert dr.get(f'{REVUE}?classe=mel%00').status_code == 400
    assert valider(dr, analyse, classe='mel\x00').status_code == 400
    analyse.refresh_from_db()
    assert analyse.statut == StatutAnalyse.ANALYSEE  # rien n'a été validé


# API-V20 : la file dit au praticien quelles analyses lui sont confiées
def test_file_indique_l_affectation(dr, praticien, nouvelle_analyse):
    collegue = User.objects.create_user('collegue@exemple.tn', 'x', role=Role.PRATICIEN)
    a_moi, a_lui = nouvelle_analyse(CERTAIN), nouvelle_analyse(CERTAIN)
    services.affecter(a_moi, praticien)
    services.affecter(a_lui, collegue)
    nouvelle_analyse(CERTAIN)

    affectees = {a['id']: a['affectee_a'] for a in dr.get(REVUE).json()['results']}

    assert affectees[str(a_moi.pk)] == 'moi'
    assert affectees[str(a_lui.pk)] == 'collegue@exemple.tn'
    assert list(affectees.values()).count(None) == 1
