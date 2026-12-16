import numpy as np
import pytest

torch = pytest.importorskip('torch')

from entrainer import (  # noqa: E402
    MELANOME,
    choisir_seuil_melanome,
    couleur_constante,
    decider,
    energie,
    evaluer,
    mesures_melanome,
    predire,
    reglages_par_domaine,
)


def probabilites_parfaites(cibles, classes=7):
    probabilites = np.full((len(cibles), classes), 0.01)
    probabilites[np.arange(len(cibles)), cibles] = 0.94
    return probabilites


# UNIT-ML01 : un modèle parfait a une AUC de 1 et ne rate aucun mélanome
def test_metriques_modele_parfait():
    cibles = np.array([0, 1, 2, 3, 4, 5, 6, 4, 5, 5])

    mesures = evaluer(probabilites_parfaites(cibles), cibles)

    assert mesures['auc_macro'] == pytest.approx(1)
    assert mesures['melanome'] == {'sensibilite': 1.0, 'specificite': 1.0, 'auc': 1.0}


# UNIT-ML02 : sensibilité et spécificité calculées sur le mélanome seul
def test_melanome_manque():
    cibles = np.array([MELANOME, MELANOME, 5, 5])
    predictions = np.array([MELANOME, 5, 5, MELANOME])  # 1 mélanome raté, 1 fausse alerte
    probabilites = probabilites_parfaites(predictions)

    mesures = mesures_melanome(probabilites, cibles, predictions)

    assert mesures['sensibilite'] == 0.5
    assert mesures['specificite'] == 0.5


# UNIT-ML03 : sans mélanome dans le jeu, la mesure n'a pas de sens
def test_melanome_absent():
    cibles = np.array([5, 5, 2])

    assert mesures_melanome(probabilites_parfaites(cibles), cibles, cibles) is None


# UNIT-ML04 : l'énergie est plus haute quand le modèle ne reconnaît rien
def test_energie_hors_domaine_plus_haute():
    connu = torch.tensor([[9.0, 0, 0, 0, 0, 0, 0]])  # une classe nette
    inconnu = torch.zeros(1, 7)  # aucune classe ne ressort

    assert energie(inconnu, 1.0)[0] > energie(connu, 1.0)[0]


# UNIT-ML06 : au-dessus du seuil, « mel » l'emporte même s'il n'est pas la classe la plus probable
def test_seuil_melanome():
    probabilites = np.array([[0.05, 0, 0, 0, 0.30, 0.65, 0], [0.05, 0, 0, 0, 0.20, 0.75, 0]])

    assert decider(probabilites).tolist() == [5, 5]
    assert decider(probabilites, seuil_melanome=0.25).tolist() == [MELANOME, 5]


# UNIT-ML07 : le seuil choisi atteint la sensibilité visée, le plus haut possible
def test_choix_du_seuil_melanome():
    # Quatre mélanomes, probabilités mel 0,9 / 0,6 / 0,35 / 0,1 ; un nævus.
    probabilites = np.zeros((5, 7))
    probabilites[:, MELANOME] = [0.9, 0.6, 0.35, 0.1, 0.4]
    probabilites[:, 5] = 1 - probabilites[:, MELANOME]
    cibles = np.array([MELANOME] * 4 + [5])

    assert choisir_seuil_melanome(probabilites, cibles, cible=0.75) == 0.35
    assert choisir_seuil_melanome(probabilites, cibles, cible=0.5) is None  # l'argmax suffit


# UNIT-ML08 : avec TTA, tourner ou retourner l'image ne change pas la prédiction
@torch.no_grad()
def test_tta_invariante_par_rotation():
    # Un réseau qui, seul, dépend de l'orientation : chaque pixel a son propre poids.
    torch.manual_seed(0)
    modele = torch.nn.Sequential(torch.nn.Flatten(), torch.nn.Linear(3 * 8 * 8, 7)).eval()
    image = torch.rand(1, 3, 8, 8)
    lot = [(image, 0)]
    tournee = [(torch.flip(torch.rot90(image, 1, dims=(2, 3)), dims=(3,)), 0)]

    sans_tta = predire(modele, lot, 'cpu'), predire(modele, tournee, 'cpu')
    avec_tta = predire(modele, lot, 'cpu', tta=True), predire(modele, tournee, 'cpu', tta=True)

    assert not torch.allclose(*sans_tta, atol=1e-4)
    assert torch.allclose(*avec_tta, atol=1e-4)


# UNIT-ML11 : couleur constante, un éclairage jaune redevient neutre et les contrastes restent
def test_couleur_constante():
    gris = np.tile(np.linspace(60, 200, 50, dtype=np.float32)[:, None, None], (1, 50, 3))
    jaune = gris * np.array([1.2, 1.05, 0.7], dtype=np.float32)

    corrigee = couleur_constante(jaune)

    moyennes = corrigee.mean(axis=(0, 1))
    assert moyennes.max() - moyennes.min() < 1  # plus de dominante
    assert corrigee[-1, 0, 0] > corrigee[0, 0, 0]  # le clair reste plus clair que le sombre


# UNIT-ML12 : un réglage par domaine assez représenté, aucun s'il n'y a qu'un domaine
def test_reglages_par_domaine():
    generateur = torch.Generator().manual_seed(0)
    logits = torch.randn(400, 7, generator=generateur) * 2
    cibles = np.arange(400) % 7
    deux = np.array(['dermoscopique'] * 250 + ['smartphone'] * 150)
    rare = np.array(['dermoscopique'] * 300 + ['smartphone'] * 100)

    assert reglages_par_domaine(logits, cibles, np.array(['dermoscopique'] * 400)) == {}
    assert set(reglages_par_domaine(logits, cibles, deux)) == {'dermoscopique', 'smartphone'}
    reglage = reglages_par_domaine(logits, cibles, rare)
    assert set(reglage) == {'dermoscopique'}  # 100 photos : réglages communs
    assert set(reglage['dermoscopique']) == {'temperature', 'seuil_melanome', 'seuil_ood'}
