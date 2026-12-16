from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

CLASSES = ['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc']

PAD_VERS_HAM = {
    'ACK': 'akiec',
    'SCC': 'akiec',
    'BCC': 'bcc',
    'SEK': 'bkl',
    'MEL': 'mel',
    'NEV': 'nv',
}
ISIC_VERS_HAM = {
    'AK': 'akiec',
    'SCC': 'akiec',
    'BCC': 'bcc',
    'BKL': 'bkl',
    'DF': 'df',
    'MEL': 'mel',
    'NV': 'nv',
    'VASC': 'vasc',
}


def indexer_images(dossier):
    return {chemin.name: chemin for chemin in Path(dossier).rglob('*') if chemin.is_file()}


def verifier_images(tableau, source):
    if tableau['chemin'].isna().all():
        raise ValueError(
            f'{source} : métadonnées trouvées mais aucune image. '
            'Les images sont-elles encore dans des archives zip ?'
        )
    return tableau


def charger_ham(dossier):
    images = indexer_images(dossier)
    meta = pd.read_csv(Path(dossier) / 'HAM10000_metadata.csv')
    tableau = pd.DataFrame(
        {
            'chemin': (meta['image_id'] + '.jpg').map(images),
            'image': meta['image_id'],
            'lesion': 'ham-' + meta['lesion_id'].astype(str),
            'classe': meta['dx'],
            'domaine': 'dermoscopique',
            'source': 'ham',
        }
    )
    return verifier_images(tableau, 'HAM10000')


def charger_isic(dossier, deja_vues=()):
    images = indexer_images(dossier)
    verites = pd.read_csv(Path(dossier) / 'ISIC_2019_Training_GroundTruth.csv')
    colonnes = list(ISIC_VERS_HAM)
    classe = verites[colonnes].idxmax(axis=1).where(verites[colonnes].max(axis=1) == 1)
    tableau = pd.DataFrame(
        {
            'chemin': (verites['image'] + '.jpg').map(images),
            'image': verites['image'],
            'classe': classe.map(ISIC_VERS_HAM),
            'domaine': 'dermoscopique',
            'source': 'isic',
        }
    )
    lesions = Path(dossier) / 'ISIC_2019_Training_Metadata.csv'
    if lesions.exists():
        lesion_id = pd.read_csv(lesions).set_index('image')['lesion_id']
        tableau['lesion'] = tableau['image'].map(lesion_id)
    else:
        tableau['lesion'] = None
    tableau['lesion'] = 'isic-' + tableau['lesion'].fillna(tableau['image']).astype(str)
    tableau = tableau[~tableau['image'].isin(set(deja_vues))]
    return verifier_images(tableau, 'ISIC 2019')


def charger_pad(dossier):
    images = indexer_images(dossier)
    meta = pd.read_csv(Path(dossier) / 'metadata.csv')
    tableau = pd.DataFrame(
        {
            'chemin': meta['img_id'].map(images),
            'image': meta['img_id'],
            'lesion': 'pad-' + meta['lesion_id'].astype(str),
            'classe': meta['diagnostic'].map(PAD_VERS_HAM),
            'domaine': 'smartphone',
            'source': 'pad',
        }
    )
    return verifier_images(tableau, 'PAD-UFES-20')


def charger(dossier_ham, dossier_pad=None, dossier_isic=None):
    ham = charger_ham(dossier_ham)
    parties = [ham]
    if dossier_isic:
        parties.append(charger_isic(dossier_isic, deja_vues=ham['image']))
    if dossier_pad:
        parties.append(charger_pad(dossier_pad))
    tableau = pd.concat(parties, ignore_index=True)
    return tableau.dropna(subset=['chemin', 'classe']).reset_index(drop=True)


def separer(tableau, graine=42):
    strate = tableau['domaine'] + '-' + tableau['classe']
    decoupe = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=graine)
    plis = [test for _, test in decoupe.split(tableau, strate, tableau['lesion'])]
    tableau = tableau.copy()
    tableau['jeu'] = 'train'
    tableau.iloc[plis[0], tableau.columns.get_loc('jeu')] = 'val'
    tableau.iloc[plis[1], tableau.columns.get_loc('jeu')] = 'test'
    return tableau
