import argparse
import json
import random
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import torch
from donnees import CLASSES, charger, separer
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from torch import nn
from torch.optim.swa_utils import AveragedModel, get_ema_multi_avg_fn
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
from torchvision import models, transforms

MOYENNE = [0.485, 0.456, 0.406]
ECART = [0.229, 0.224, 0.225]


class QuartDeTour:
    def __call__(self, image):
        return image.rotate(90 * random.randrange(4), expand=True)


def couleur_constante(pixels, p=6):
    norme = np.power(np.mean(np.power(pixels, p), axis=(0, 1)), 1 / p)
    return np.clip(pixels * norme.mean() / np.maximum(norme, 1e-6), 0, 255)


class CouleurConstante:
    def __call__(self, image):
        pixels = couleur_constante(np.asarray(image, dtype=np.float32))
        return Image.fromarray(pixels.astype(np.uint8))


def transformations(taille, couleur=True):
    constante = [CouleurConstante()] if couleur else []
    augmentation = transforms.Compose(
        [
            QuartDeTour(),
            transforms.RandomResizedCrop(taille, scale=(0.7, 1.0)),
            transforms.RandomHorizontalFlip(),
            *constante,
            transforms.ColorJitter(0.2, 0.2, 0.2, 0.02),
            transforms.ToTensor(),
            transforms.Normalize(MOYENNE, ECART),
            transforms.RandomErasing(p=0.25, scale=(0.02, 0.15)),
        ]
    )
    evaluation = transforms.Compose(
        [
            transforms.Resize((taille, taille)),
            *constante,
            transforms.ToTensor(),
            transforms.Normalize(MOYENNE, ECART),
        ]
    )
    return augmentation, evaluation


class Images(Dataset):
    def __init__(self, tableau, transformation):
        self.chemins = tableau['chemin'].tolist()
        self.cibles = [CLASSES.index(classe) for classe in tableau['classe']]
        self.transformation = transformation

    def __len__(self):
        return len(self.chemins)

    def __getitem__(self, indice):
        with Image.open(self.chemins[indice]) as image:
            return self.transformation(image.convert('RGB')), self.cibles[indice]


def echantillonneur(tableau):
    groupe = tableau['domaine'] + '-' + tableau['classe']
    poids = 1 / groupe.map(groupe.value_counts())
    return WeightedRandomSampler(poids.tolist(), len(tableau))


class Reseau(nn.Module):
    def __init__(self, features, canaux):
        super().__init__()
        self.features = features
        self.avgpool = nn.AdaptiveAvgPool2d(1)
        self.classifier = nn.Sequential(nn.Dropout(0.2), nn.Linear(canaux, len(CLASSES)))

    def forward(self, entree):
        return self.classifier(torch.flatten(self.avgpool(self.features(entree)), 1))


ARCHITECTURES = {
    'efficientnet_b0': (
        models.efficientnet_b0,
        models.EfficientNet_B0_Weights.DEFAULT,
        lambda reseau: reseau.features,
        1280,
    ),
    'efficientnet_b3': (
        models.efficientnet_b3,
        models.EfficientNet_B3_Weights.DEFAULT,
        lambda reseau: reseau.features,
        1536,
    ),
    'resnet50': (
        models.resnet50,
        models.ResNet50_Weights.DEFAULT,
        lambda reseau: nn.Sequential(*list(reseau.children())[:-2]),
        2048,
    ),
    'mobilenet_v3': (
        models.mobilenet_v3_large,
        models.MobileNet_V3_Large_Weights.DEFAULT,
        lambda reseau: reseau.features,
        960,
    ),
}


def creer_modele(architecture, preentraine):
    fabrique, poids, extracteur, canaux = ARCHITECTURES[architecture]
    return Reseau(extracteur(fabrique(weights=poids if preentraine else None)), canaux)


def geler(modele, gele):
    for parametre in modele.features.parameters():
        parametre.requires_grad = not gele


def vues_tta(lot):
    tournees = [torch.rot90(lot, k, dims=(2, 3)) for k in range(4)]
    return tournees + [torch.flip(vue, dims=(3,)) for vue in tournees]


@torch.no_grad()
def predire(modele, chargeur, appareil, tta=False):
    modele.eval()
    sorties = []
    for lot, _ in chargeur:
        lot = lot.to(appareil)
        vues = vues_tta(lot) if tta else [lot]
        sorties.append(torch.stack([modele(vue) for vue in vues]).mean(0).cpu())
    return torch.cat(sorties)


class FocalLoss(nn.Module):
    def __init__(self, gamma=2.0, label_smoothing=0.1):
        super().__init__()
        self.gamma = gamma
        self.label_smoothing = label_smoothing

    def forward(self, logits, cibles):
        ce = nn.functional.cross_entropy(
            logits, cibles, label_smoothing=self.label_smoothing, reduction='none'
        )
        p_t = torch.exp(-ce)
        return ((1 - p_t) ** self.gamma * ce).mean()


def une_epoque(modele, chargeur, optimiseur, perte, appareil, echelle, ema=None):
    modele.train()
    total, nombre = 0.0, 0
    for lot, cibles in chargeur:
        optimiseur.zero_grad(set_to_none=True)
        with torch.autocast(appareil.type, enabled=appareil.type == 'cuda'):
            erreur = perte(modele(lot.to(appareil)), cibles.to(appareil))
        echelle.scale(erreur).backward()
        echelle.step(optimiseur)
        echelle.update()
        if ema is not None:
            ema.update_parameters(modele)
        total, nombre = total + erreur.item() * len(cibles), nombre + len(cibles)
    return total / nombre


def calibrer(logits, cibles):
    log_t = torch.zeros(1, requires_grad=True)
    optimiseur = torch.optim.LBFGS([log_t], lr=0.1, max_iter=100)
    perte = nn.CrossEntropyLoss()

    def fermeture():
        optimiseur.zero_grad()
        erreur = perte(logits / log_t.exp(), cibles)
        erreur.backward()
        return erreur

    optimiseur.step(fermeture)
    return log_t.exp().item()


def erreur_calibration(confiances, justes, tranches=15):
    bornes = np.linspace(0, 1, tranches + 1)
    total = 0.0
    for bas, haut in pairwise(bornes):
        dedans = (confiances > bas) & (confiances <= haut)
        if dedans.any():
            total += dedans.mean() * abs(justes[dedans].mean() - confiances[dedans].mean())
    return float(total)


MELANOME = CLASSES.index('mel')
PERCENTILE_OOD = 95
SENSIBILITE_MELANOME_CIBLE = 0.85
DECROISSANCE_EMA = 0.998
MIN_IMAGES_DOMAINE = 150


def decider(probabilites, seuil_melanome=None):
    predictions = probabilites.argmax(1)
    if seuil_melanome is not None:
        predictions = np.where(probabilites[:, MELANOME] >= seuil_melanome, MELANOME, predictions)
    return predictions


def choisir_seuil_melanome(probabilites, cibles, cible=SENSIBILITE_MELANOME_CIBLE):
    vrais = cibles == MELANOME
    if not vrais.any():
        return None
    for seuil in np.round(np.arange(0.50, 0.04, -0.01), 2):
        if (probabilites[vrais, MELANOME] >= seuil).mean() >= cible:
            return None if seuil >= 0.5 else float(seuil)
    return 0.05


def auc_par_classe(probabilites, cibles, etiquettes):
    return {
        CLASSES[k]: float(roc_auc_score(cibles == k, probabilites[:, k]))
        for k in etiquettes
        if 0 < (cibles == k).sum() < len(cibles)
    }


def mesures_melanome(probabilites, cibles, predictions):
    vrai, predit = cibles == MELANOME, predictions == MELANOME
    if not vrai.any() or vrai.all():
        return None
    return {
        'sensibilite': float((predit & vrai).sum() / vrai.sum()),
        'specificite': float((~predit & ~vrai).sum() / (~vrai).sum()),
        'auc': float(roc_auc_score(vrai, probabilites[:, MELANOME])),
    }


def evaluer(probabilites, cibles, seuil_melanome=None):
    predictions = decider(probabilites, seuil_melanome)
    confiances = probabilites.max(1)
    justes = predictions == cibles
    etiquettes = sorted(set(cibles.tolist()))
    options = {'labels': etiquettes, 'average': None, 'zero_division': 0}
    rappels = recall_score(cibles, predictions, **options)
    precisions = precision_score(cibles, predictions, **options)
    f1s = f1_score(cibles, predictions, **options)
    seuils = {}
    for seuil in (0.5, 0.6, 0.7, 0.8, 0.9):
        gardees = confiances >= seuil
        seuils[str(seuil)] = {
            'couverture': float(gardees.mean()),
            'justesse': float(justes[gardees].mean()) if gardees.any() else None,
        }
    return {
        'images': len(cibles),
        'accuracy': float(accuracy_score(cibles, predictions)),
        'balanced_accuracy': float(balanced_accuracy_score(cibles, predictions)),
        'f1_macro': float(
            f1_score(cibles, predictions, labels=etiquettes, average='macro', zero_division=0)
        ),
        'rappel_par_classe': {
            CLASSES[e]: float(r) for e, r in zip(etiquettes, rappels, strict=True)
        },
        'precision_par_classe': {
            CLASSES[e]: float(p) for e, p in zip(etiquettes, precisions, strict=True)
        },
        'f1_par_classe': {CLASSES[e]: float(f) for e, f in zip(etiquettes, f1s, strict=True)},
        'auc_par_classe': (aucs := auc_par_classe(probabilites, cibles, etiquettes)),
        'auc_macro': float(np.mean(list(aucs.values()))) if aucs else None,
        'melanome': mesures_melanome(probabilites, cibles, predictions),
        'ece': erreur_calibration(confiances, justes),
        'par_seuil': seuils,
        'matrice_confusion': confusion_matrix(
            cibles, predictions, labels=range(len(CLASSES))
        ).tolist(),
    }


def energie(logits, temperature):
    return (-temperature * torch.logsumexp(logits / temperature, dim=1)).numpy()


class PourExport(nn.Module):
    def __init__(self, modele):
        super().__init__()
        self.modele = modele

    def forward(self, entree):
        activations = self.modele.features(entree)
        aplati = torch.flatten(self.modele.avgpool(activations), 1)
        return self.modele.classifier(aplati), activations


def exporter(
    modele,
    temperature,
    version,
    sortie,
    taille,
    seuil_ood,
    tta=False,
    seuil_mel=None,
    couleur=False,
    domaines=None,
):
    modele = modele.cpu().eval()
    torch.onnx.export(
        PourExport(modele),
        torch.zeros(1, 3, taille, taille),
        sortie / 'modele.onnx',
        input_names=['image'],
        output_names=['logits', 'activations'],
        dynamic_axes={'image': {0: 'lot'}},
        opset_version=17,
        dynamo=False,
    )
    modele.eval()
    meta = {
        'version': version,
        'classes': CLASSES,
        'temperature': temperature,
        'taille': taille,
        'moyenne': MOYENNE,
        'ecart': ECART,
        'poids_classifieur': modele.classifier[1].weight.detach().tolist(),
        'seuil_ood': seuil_ood,
        'tta': tta,
        'seuil_melanome': seuil_mel,
        'couleur_constante': couleur,
        'domaines': domaines or {},
    }
    (sortie / 'meta.json').write_text(json.dumps(meta), encoding='utf-8')


@torch.no_grad()
def latence_cpu(modele, taille, essais=30):
    modele = modele.cpu().eval()
    entree = torch.zeros(1, 3, taille, taille)
    for _ in range(5):
        modele(entree)
    debut = time.perf_counter()
    for _ in range(essais):
        modele(entree)
    return (time.perf_counter() - debut) / essais * 1000


def journaliser(arguments, rapport, sortie):
    import mlflow

    mlflow.set_tracking_uri(f'sqlite:///{(sortie / "mlflow.db").as_posix()}')
    mlflow.set_experiment('skinlens')
    with mlflow.start_run(run_name=arguments.version):
        mlflow.log_params(
            {cle: valeur for cle, valeur in vars(arguments).items() if cle not in ('ham', 'pad')}
        )
        mlflow.log_metric('temperature', rapport['temperature'])
        for domaine, mesures in rapport['test'].items():
            mlflow.log_metric(f'{domaine}_balanced_accuracy', mesures['balanced_accuracy'])
            mlflow.log_metric(f'{domaine}_f1_macro', mesures['f1_macro'])
            mlflow.log_metric(f'{domaine}_ece', mesures['ece'])
            if mesures['auc_macro'] is not None:
                mlflow.log_metric(f'{domaine}_auc_macro', mesures['auc_macro'])
            if mesures['melanome']:
                mlflow.log_metric(
                    f'{domaine}_melanome_sensibilite', mesures['melanome']['sensibilite']
                )
        mlflow.log_artifact(str(sortie / 'rapport.json'))


def analyser_arguments():
    parseur = argparse.ArgumentParser()
    parseur.add_argument('--ham', required=True)
    parseur.add_argument('--pad', help='dossier de PAD-UFES-20 (facultatif : images smartphone)')
    parseur.add_argument('--sortie', default='artefacts', type=Path)
    parseur.add_argument('--version', required=True)
    parseur.add_argument('--architecture', choices=ARCHITECTURES, default='efficientnet_b0')
    parseur.add_argument('--taille', type=int, default=224, help='côté des images en pixels')
    parseur.add_argument('--epoques-tete', type=int, default=3)
    parseur.add_argument('--epoques-fines', type=int, default=25)
    parseur.add_argument('--patience', type=int, default=5)
    parseur.add_argument('--lr-tete', type=float, default=1e-3, help='apprentissage de la tête')
    parseur.add_argument(
        '--lr-fin', type=float, default=1e-4, help='fine-tuning : plus bas si sur-apprentissage'
    )
    parseur.add_argument('--lot', type=int, default=32)
    parseur.add_argument('--workers', type=int, default=2)
    parseur.add_argument('--sans-preentrainement', action='store_true')
    parseur.add_argument('--isic', help="dossier d'ISIC 2019 (facultatif, dédoublonné de HAM)")
    parseur.add_argument('--sans-tta', action='store_true', help='pas de moyenne des 8 vues')
    parseur.add_argument('--sans-couleur', action='store_true', help='pas de couleur constante')
    parseur.add_argument('--sans-ema', action='store_true', help='pas de moyenne glissante')
    parseur.add_argument('--mlflow', action='store_true')
    return parseur.parse_args()


def chargeurs(arguments):
    tableau = separer(charger(arguments.ham, arguments.pad, arguments.isic))
    jeux = {nom: tableau[tableau['jeu'] == nom] for nom in ('train', 'val', 'test')}
    print(tableau.groupby(['jeu', 'source']).size().to_string())
    augmentation, evaluation = transformations(arguments.taille, not arguments.sans_couleur)
    options = {'batch_size': arguments.lot, 'num_workers': arguments.workers}
    train = DataLoader(
        Images(jeux['train'], augmentation),
        sampler=echantillonneur(jeux['train']),
        drop_last=True,
        **options,
    )
    val = DataLoader(Images(jeux['val'], evaluation), **options)
    test = DataLoader(Images(jeux['test'], evaluation), **options)
    return jeux, train, val, test


def entrainer(modele, train, val, arguments, appareil):
    perte = FocalLoss(gamma=2.0, label_smoothing=0.1)
    echelle = torch.amp.GradScaler(enabled=appareil.type == 'cuda')
    cibles_val = torch.as_tensor(val.dataset.cibles)
    historique = []

    def mesurer(phase, perte_train, evalue=modele):
        logits = predire(evalue, val, appareil)
        ligne = {
            'phase': phase,
            'perte_train': perte_train,
            'perte_val': nn.functional.cross_entropy(logits, cibles_val).item(),
            'ba_val': balanced_accuracy_score(cibles_val, logits.argmax(1)),
        }
        historique.append(ligne)
        print(f'epoque {len(historique)} ({phase}): BA val = {ligne["ba_val"]:.4f}')
        return ligne['ba_val']

    geler(modele, True)
    optimiseur = torch.optim.AdamW(modele.classifier.parameters(), lr=arguments.lr_tete)
    for _ in range(arguments.epoques_tete):
        mesurer('tete', une_epoque(modele, train, optimiseur, perte, appareil, echelle))

    geler(modele, False)
    optimiseur = torch.optim.AdamW(modele.parameters(), lr=arguments.lr_fin, weight_decay=1e-4)
    planning = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimiseur, T_max=max(arguments.epoques_fines, 1)
    )
    ema = None
    if not arguments.sans_ema:
        moyenne = get_ema_multi_avg_fn(DECROISSANCE_EMA)
        ema = AveragedModel(modele, multi_avg_fn=moyenne, use_buffers=True)
    evalue = ema.module if ema else modele
    meilleur, sans_progres, epoques = -1.0, 0, 0
    etat = {cle: v.cpu().clone() for cle, v in modele.state_dict().items()}
    while epoques < arguments.epoques_fines and sans_progres < arguments.patience:
        perte_train = une_epoque(modele, train, optimiseur, perte, appareil, echelle, ema)
        score = mesurer('fine', perte_train, evalue)
        planning.step()
        epoques += 1
        sans_progres = 0 if score > meilleur else sans_progres + 1
        if score > meilleur:
            meilleur = score
            etat = {cle: v.cpu().clone() for cle, v in evalue.state_dict().items()}
    modele.load_state_dict(etat)
    return meilleur, epoques, historique


def graines(valeur=42):
    random.seed(valeur)
    np.random.seed(valeur)
    torch.manual_seed(valeur)


def calibrer_et_evaluer(logits_val, logits_test, cibles_val, cibles_test, domaines, seuil_mel):
    temperature = calibrer(logits_val, torch.as_tensor(cibles_val))
    probabilites = torch.softmax(logits_test / temperature, 1).numpy()
    test = {
        domaine: evaluer(
            probabilites[domaines == domaine], cibles_test[domaines == domaine], seuil_mel
        )
        for domaine in sorted(set(domaines))
    }
    return temperature, test


def reglages(logits_val, cibles_val):
    temperature = calibrer(logits_val, torch.as_tensor(cibles_val))
    probabilites = torch.softmax(logits_val / temperature, 1).numpy()
    return {
        'temperature': temperature,
        'seuil_melanome': choisir_seuil_melanome(probabilites, cibles_val),
        'seuil_ood': float(np.percentile(energie(logits_val, temperature), PERCENTILE_OOD)),
    }


def reglages_par_domaine(logits_val, cibles_val, domaines_val):
    if len(set(domaines_val)) < 2:
        return {}
    return {
        domaine: reglages(logits_val[domaines_val == domaine], cibles_val[domaines_val == domaine])
        for domaine in sorted(set(domaines_val))
        if (domaines_val == domaine).sum() >= MIN_IMAGES_DOMAINE
    }


def evaluer_par_domaine(logits_test, cibles_test, domaines, communs, par_domaine):
    resultats = {}
    for domaine in sorted(set(domaines)):
        reglage = par_domaine.get(domaine, communs)
        dedans = domaines == domaine
        probabilites = torch.softmax(logits_test[dedans] / reglage['temperature'], 1).numpy()
        resultats[domaine] = evaluer(probabilites, cibles_test[dedans], reglage['seuil_melanome'])
    return resultats


def main():
    arguments = analyser_arguments()
    debut = time.perf_counter()
    graines()
    arguments.sortie.mkdir(parents=True, exist_ok=True)
    appareil = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    tta = not arguments.sans_tta

    jeux, train, val, test = chargeurs(arguments)
    preentraine = not arguments.sans_preentrainement
    modele = creer_modele(arguments.architecture, preentraine).to(appareil)
    meilleur, epoques, historique = entrainer(modele, train, val, arguments, appareil)

    cibles_val, cibles_test = np.array(val.dataset.cibles), np.array(test.dataset.cibles)
    domaines = jeux['test']['domaine'].to_numpy()
    _, test_simple = calibrer_et_evaluer(
        predire(modele, val, appareil),
        predire(modele, test, appareil),
        cibles_val,
        cibles_test,
        domaines,
        None,
    )
    logits_val, logits_test = (
        predire(modele, val, appareil, tta),
        predire(modele, test, appareil, tta),
    )
    communs = reglages(logits_val, cibles_val)
    par_domaine = reglages_par_domaine(logits_val, cibles_val, jeux['val']['domaine'].to_numpy())
    test_final = evaluer_par_domaine(logits_test, cibles_test, domaines, communs, par_domaine)
    temperature, seuil_mel, seuil_ood = (
        communs['temperature'],
        communs['seuil_melanome'],
        communs['seuil_ood'],
    )

    rapport = {
        'version': arguments.version,
        'architecture': arguments.architecture,
        'taille': arguments.taille,
        'preentraine': preentraine,
        'lr_tete': arguments.lr_tete,
        'lr_fin': arguments.lr_fin,
        'tta': tta,
        'seuil_melanome': seuil_mel,
        'couleur_constante': not arguments.sans_couleur,
        'ema': not arguments.sans_ema,
        'domaines': par_domaine,
        'sources': jeux['train']['source'].value_counts().to_dict(),
        'parametres': sum(p.numel() for p in modele.parameters()),
        'epoques_fines': epoques,
        'images': {nom: len(jeu) for nom, jeu in jeux.items()},
        'temperature': temperature,
        'balanced_accuracy_val': float(meilleur),
        'historique': historique,
        'ood': {
            'seuil_energie': seuil_ood,
            'rejet_attendu': (100 - PERCENTILE_OOD) / 100,
            'rejet_test': float((energie(logits_test, temperature) > seuil_ood).mean()),
        },
        'test': test_final,
        'test_reference': test_simple,
    }
    exporter(
        modele,
        temperature,
        arguments.version,
        arguments.sortie,
        arguments.taille,
        seuil_ood,
        tta,
        seuil_mel,
        not arguments.sans_couleur,
        par_domaine,
    )
    rapport['taille_mo'] = round((arguments.sortie / 'modele.onnx').stat().st_size / 2**20, 1)
    rapport['latence_ms_cpu'] = round(latence_cpu(modele, arguments.taille), 1)
    rapport['duree_entrainement_min'] = round((time.perf_counter() - debut) / 60, 1)
    (arguments.sortie / 'rapport.json').write_text(
        json.dumps(rapport, indent=2, ensure_ascii=False), encoding='utf-8'
    )
    if arguments.mlflow:
        journaliser(arguments, rapport, arguments.sortie)
    for domaine in rapport['test']:
        avant, apres = test_simple[domaine], test_final[domaine]
        print(
            f'{domaine}: BA {avant["balanced_accuracy"]:.3f} -> {apres["balanced_accuracy"]:.3f}, '
            f'sensibilité mélanome {(avant["melanome"] or {}).get("sensibilite")} -> '
            f'{(apres["melanome"] or {}).get("sensibilite")}'
        )


if __name__ == '__main__':
    main()
