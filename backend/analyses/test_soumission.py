import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from analyses import services
from analyses.models import Analyse, Consentement, StatutAnalyse

pytestmark = [pytest.mark.api, pytest.mark.django_db]

CONSENTEMENT = '/api/consentement/'


def url_analyses(lesion):
    return f'/api/lesions/{lesion.pk}/analyses/'


def fichiers_stockes(dossier):
    return [chemin for chemin in dossier.rglob('*') if chemin.is_file()]


def soumettre(client, lesion, fichier, type_image='smartphone'):
    return client.post(
        url_analyses(lesion), {'image': fichier, 'type_image': type_image}, format='multipart'
    )


@pytest.fixture
def analyse(patient, lesion, image, client_de):
    services.donner_consentement(patient)
    identifiant = soumettre(client_de(patient), lesion, image()).json()['id']
    return Analyse.objects.get(pk=identifiant)


# API-RG01
def test_pas_de_consentement_au_depart(patient, client_de):
    assert client_de(patient).get(CONSENTEMENT).json() == {'actif': False, 'donne_le': None}


# API-RG02
def test_consentement_horodate(patient, client_de):
    corps = client_de(patient).post(CONSENTEMENT).json()

    assert corps['actif'] is True
    assert corps['donne_le'] is not None


# API-RG03
def test_donner_deux_fois_ne_cree_qu_une_ligne(patient, client_de):
    client = client_de(patient)
    client.post(CONSENTEMENT)
    client.post(CONSENTEMENT)

    assert Consentement.objects.count() == 1


# INT-RG01 : la base garantit aussi la règle
def test_base_refuse_deux_consentements_actifs(patient):
    Consentement.objects.create(patient=patient)

    with pytest.raises(IntegrityError), transaction.atomic():
        Consentement.objects.create(patient=patient)


# API-RG04
def test_retrait_garde_la_preuve(patient, client_de):
    client = client_de(patient)
    client.post(CONSENTEMENT)

    assert client.delete(CONSENTEMENT).status_code == 204

    assert client.get(CONSENTEMENT).json()['actif'] is False
    assert Consentement.objects.get().retire_le is not None


# API-RG05
def test_consentement_peut_etre_redonne(patient, client_de):
    client = client_de(patient)
    client.post(CONSENTEMENT)
    client.delete(CONSENTEMENT)

    assert client.post(CONSENTEMENT).json()['actif'] is True
    assert Consentement.objects.count() == 2


# API-RG06 : sécurité
def test_consentement_reserve_au_patient(praticien, client_de):
    assert client_de(praticien).post(CONSENTEMENT).status_code == 403


# API-UP01 : RM1
def test_sans_consentement_rien_n_est_enregistre(
    patient, lesion, image, client_de, stockage_temporaire
):
    reponse = soumettre(client_de(patient), lesion, image())

    assert reponse.status_code == 403
    assert not Analyse.objects.exists()
    assert fichiers_stockes(stockage_temporaire) == []


# API-UP02 : RM1
def test_apres_retrait_soumission_refusee(patient, lesion, image, client_de):
    services.donner_consentement(patient)
    services.retirer_consentement(patient)

    assert soumettre(client_de(patient), lesion, image()).status_code == 403


# API-UP03 : RM1
def test_soumission_valide(patient, lesion, image, client_de):
    consentement = services.donner_consentement(patient)

    reponse = soumettre(client_de(patient), lesion, image())

    assert reponse.status_code == 201
    corps = reponse.json()
    assert corps['statut'] == StatutAnalyse.ANALYSEE
    assert corps['type_image'] == 'smartphone'
    assert 'image' not in corps
    assert Analyse.objects.get().consentement == consentement


# API-UP04 : sécurité
def test_nom_du_fichier_client_non_conserve(analyse):
    assert 'photo-sara' not in analyse.image.name
    assert analyse.image.name.endswith('.jpeg')


# API-UP05
@pytest.mark.parametrize(
    'contenu', [b'<script>alert(1)</script>', b'', b'\xff\xd8\xff pas une vraie image']
)
def test_faux_fichier_refuse(contenu, patient, lesion, client_de):
    services.donner_consentement(patient)
    faux = SimpleUploadedFile('lesion.jpg', contenu)

    reponse = soumettre(client_de(patient), lesion, faux)

    assert reponse.status_code == 400
    assert 'image' in reponse.json()


# API-UP06
def test_gif_refuse(patient, lesion, image, client_de):
    services.donner_consentement(patient)

    reponse = soumettre(client_de(patient), lesion, image('GIF', nom='a.gif'))

    assert reponse.status_code == 400


# API-UP07 : valeur limite
def test_image_trop_petite_refusee(patient, lesion, image, client_de):
    services.donner_consentement(patient)

    reponse = soumettre(client_de(patient), lesion, image(taille=(223, 300)))

    assert reponse.status_code == 400


# API-UP08
def test_png_accepte(patient, lesion, image, client_de):
    services.donner_consentement(patient)

    assert soumettre(client_de(patient), lesion, image('PNG', nom='a.png')).status_code == 201


# API-UP09
def test_type_image_inconnu_refuse(patient, lesion, image, client_de):
    services.donner_consentement(patient)

    reponse = soumettre(client_de(patient), lesion, image(), type_image='radio')

    assert reponse.status_code == 400
    assert 'type_image' in reponse.json()


# API-UP10 : RM5
def test_soumission_sur_la_lesion_d_un_autre(autre_patient, lesion, image, client_de):
    services.donner_consentement(autre_patient)

    assert soumettre(client_de(autre_patient), lesion, image()).status_code == 404


# API-UP11
def test_liste_des_analyses_de_la_lesion(patient, lesion, analyse, client_de):
    resultats = client_de(patient).get(url_analyses(lesion)).json()['results']

    assert [element['id'] for element in resultats] == [str(analyse.pk)]


# API-UP12 : RM5
def test_liste_d_un_autre_invisible(autre_patient, lesion, client_de):
    assert client_de(autre_patient).get(url_analyses(lesion)).status_code == 404


# API-UP13
def test_proprietaire_recupere_l_image(patient, analyse, client_de):
    reponse = client_de(patient).get(f'/api/analyses/{analyse.pk}/image/')

    assert reponse.status_code == 200
    assert reponse['Content-Type'] == 'image/jpeg'
    assert b''.join(reponse.streaming_content)[:2] == b'\xff\xd8'


# API-UP14 : RM5
def test_image_d_un_autre_invisible(autre_patient, analyse, client_de):
    assert client_de(autre_patient).get(f'/api/analyses/{analyse.pk}/image/').status_code == 404


# API-UP15 : sécurité
def test_image_refusee_sans_compte(analyse):
    assert APIClient().get(f'/api/analyses/{analyse.pk}/image/').status_code == 401


# API-UP16
def test_suppression_efface_le_fichier(patient, analyse, client_de, stockage_temporaire):
    assert client_de(patient).delete(f'/api/analyses/{analyse.pk}/').status_code == 204

    assert not Analyse.objects.exists()
    assert fichiers_stockes(stockage_temporaire) == []


# API-UP17
@pytest.mark.parametrize('statut', [StatutAnalyse.VALIDEE, StatutAnalyse.CLOTUREE])
def test_analyse_validee_non_supprimable(statut, patient, analyse, client_de, stockage_temporaire):
    Analyse.objects.update(statut=statut)

    assert client_de(patient).delete(f'/api/analyses/{analyse.pk}/').status_code == 409

    assert Analyse.objects.exists()
    assert len(fichiers_stockes(stockage_temporaire)) == 1


# API-UP18 : RM5
def test_suppression_d_un_autre_refusee(autre_patient, analyse, client_de):
    assert client_de(autre_patient).delete(f'/api/analyses/{analyse.pk}/').status_code == 404
    assert Analyse.objects.exists()


# API-UP19
def test_lesion_avec_image_non_supprimable(patient, lesion, analyse, client_de):
    reponse = client_de(patient).delete(f'/api/lesions/{lesion.pk}/')

    assert reponse.status_code == 409
    assert Analyse.objects.exists()


# API-UP20
def test_compteur_d_images_sur_la_lesion(patient, lesion, analyse, client_de):
    assert client_de(patient).get(f'/api/lesions/{lesion.pk}/').json()['nombre_analyses'] == 1
