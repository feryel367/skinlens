import pandas as pd
import pytest
from donnees import CLASSES, PAD_VERS_HAM, charger, separer


def tableau_exemple(lesions=400):
    lignes = []
    for numero in range(lesions):
        classe = CLASSES[numero % len(CLASSES)]
        domaine = 'smartphone' if numero % 2 else 'dermoscopique'
        for photo in range(1 + numero % 3):
            lignes.append(
                {
                    'chemin': f'{numero}-{photo}.jpg',
                    'lesion': f'l{numero}',
                    'classe': classe,
                    'domaine': domaine,
                }
            )
    return pd.DataFrame(lignes)


def test_aucune_lesion_a_cheval_entre_les_jeux():
    decoupe = separer(tableau_exemple())

    assert decoupe.groupby('lesion')['jeu'].nunique().max() == 1


def test_proportions_du_decoupage():
    parts = separer(tableau_exemple())['jeu'].value_counts(normalize=True)

    assert parts['train'] == pytest.approx(5 / 7, abs=0.05)
    assert parts['val'] == pytest.approx(1 / 7, abs=0.05)
    assert parts['test'] == pytest.approx(1 / 7, abs=0.05)


def test_decoupage_reproductible():
    tableau = tableau_exemple()

    assert separer(tableau)['jeu'].tolist() == separer(tableau)['jeu'].tolist()


def test_toutes_les_classes_pad_existent_dans_ham():
    assert set(PAD_VERS_HAM.values()) <= set(CLASSES)


def test_lecture_des_deux_sources(tmp_path):
    ham = tmp_path / 'ham'
    (ham / 'part_1').mkdir(parents=True)
    (ham / 'part_1' / 'ISIC_1.jpg').touch()
    pd.DataFrame({'lesion_id': ['H1'], 'image_id': ['ISIC_1'], 'dx': ['mel']}).to_csv(
        ham / 'HAM10000_metadata.csv'
    )
    pad = tmp_path / 'pad'
    (pad / 'imgs').mkdir(parents=True)
    (pad / 'imgs' / 'PAT_1.png').touch()
    pd.DataFrame(
        {'lesion_id': [7, 8], 'img_id': ['PAT_1.png', 'absente.png'], 'diagnostic': ['NEV', 'NEV']}
    ).to_csv(pad / 'metadata.csv')

    tableau = charger(ham, pad)

    assert tableau['classe'].tolist() == ['mel', 'nv']
    assert tableau['domaine'].tolist() == ['dermoscopique', 'smartphone']
    assert tableau['lesion'].tolist() == ['ham-H1', 'pad-7']
    assert charger(ham)['domaine'].tolist() == ['dermoscopique']  # PAD-UFES-20 facultatif


def ham_minimal(dossier, images=('ISIC_1',)):
    (dossier / 'part_1').mkdir(parents=True)
    for image in images:
        (dossier / 'part_1' / f'{image}.jpg').touch()
    pd.DataFrame(
        {'lesion_id': [f'H{i}' for i in range(len(images))], 'image_id': list(images), 'dx': 'mel'}
    ).to_csv(dossier / 'HAM10000_metadata.csv')
    return dossier


# UNIT-ML09 : ISIC 2019 sans doublon de HAM10000, classes ramenées aux 7 de HAM, « UNK » écarté
def test_isic_2019_dedoublonne(tmp_path):
    ham = ham_minimal(tmp_path / 'ham', images=('ISIC_1',))
    isic = tmp_path / 'isic'
    (isic / 'ISIC_2019_Training_Input').mkdir(parents=True)
    for image in ('ISIC_1', 'ISIC_2', 'ISIC_3', 'ISIC_4'):
        (isic / 'ISIC_2019_Training_Input' / f'{image}.jpg').touch()
    colonnes = ['MEL', 'NV', 'BCC', 'AK', 'BKL', 'DF', 'VASC', 'SCC', 'UNK']
    verites = pd.DataFrame(0.0, index=range(4), columns=colonnes)
    verites.loc[0, 'MEL'] = verites.loc[1, 'SCC'] = verites.loc[2, 'NV'] = verites.loc[3, 'UNK'] = 1
    verites.insert(0, 'image', ['ISIC_1', 'ISIC_2', 'ISIC_3', 'ISIC_4'])
    verites.to_csv(isic / 'ISIC_2019_Training_GroundTruth.csv', index=False)
    pd.DataFrame({'image': ['ISIC_2'], 'lesion_id': ['BCN_9']}).to_csv(
        isic / 'ISIC_2019_Training_Metadata.csv', index=False
    )

    tableau = charger(ham, dossier_isic=isic)

    assert tableau['image'].tolist() == ['ISIC_1', 'ISIC_2', 'ISIC_3']  # ISIC_1 une seule fois
    assert tableau['source'].tolist() == ['ham', 'isic', 'isic']
    assert tableau['classe'].tolist() == ['mel', 'akiec', 'nv']  # SCC -> akiec ; UNK écarté
    assert tableau['lesion'].tolist()[1:] == ['isic-BCN_9', 'isic-ISIC_3']


# UNIT-ML10 : des métadonnées sans images (archives non extraites) arrêtent tout, sans silence
def test_metadonnees_sans_images(tmp_path):
    ham = ham_minimal(tmp_path / 'ham')
    pad = tmp_path / 'pad'
    pad.mkdir()
    pd.DataFrame({'lesion_id': [7], 'img_id': ['PAT_1.png'], 'diagnostic': ['NEV']}).to_csv(
        pad / 'metadata.csv'
    )

    with pytest.raises(ValueError, match='archives zip'):
        charger(ham, pad)
