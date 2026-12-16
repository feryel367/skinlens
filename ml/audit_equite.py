import argparse
import csv
import io
import json
import random
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from analyses.domain import erreur_peau, erreur_qualite
from analyses.qualite import mesurer, part_de_peau

DEPOT = 'https://storage.googleapis.com/dx-scin-public-data'
GROUPES = {
    'FST1': 'I-II',
    'FST2': 'I-II',
    'FST3': 'III-IV',
    'FST4': 'III-IV',
    'FST5': 'V-VI',
    'FST6': 'V-VI',
}


def cas_scin(cache, par_type, graine):
    fichiers = {}
    for nom in ('scin_cases.csv', 'scin_labels.csv'):
        chemin = cache / nom
        if not chemin.exists():
            chemin.write_bytes(requests.get(f'{DEPOT}/dataset/{nom}', timeout=120).content)
        with open(chemin, encoding='utf-8') as f:
            fichiers[nom] = {ligne['case_id']: ligne for ligne in csv.DictReader(f)}
    par_groupe = defaultdict(list)
    for case_id, etiquette in fichiers['scin_labels.csv'].items():
        type_peau = etiquette.get('dermatologist_fitzpatrick_skin_type_label_1')
        image = fichiers['scin_cases.csv'].get(case_id, {}).get('image_1_path')
        if type_peau in GROUPES and image:
            par_groupe[type_peau].append({'id': case_id, 'image': image, 'type': type_peau})
    tirage = random.Random(graine)
    return [
        c
        for t in sorted(par_groupe)
        for c in tirage.sample(par_groupe[t], min(par_type, len(par_groupe[t])))
    ]


def telecharger(cas, cache):
    fichier = cache / f'{cas["id"]}.jpg'
    if fichier.exists():
        return fichier
    try:
        reponse = requests.get(f'{DEPOT}/{cas["image"]}', timeout=60)
        reponse.raise_for_status()
        with Image.open(io.BytesIO(reponse.content)) as image:
            image.convert('RGB').save(fichier, 'JPEG', quality=92)
    except (requests.RequestException, OSError):
        return None
    return fichier


def examiner(fichier, service, version):
    with open(fichier, 'rb') as f:
        nettete, luminosite = mesurer(f)
        peau = part_de_peau(f)
        contenu = f.read()
    resultat = requests.post(
        f'{service}/predire',
        files={'image': ('photo.jpg', contenu, 'image/jpeg')},
        data={'type_image': 'smartphone', 'version': version},
        timeout=120,
    ).json()
    refus = erreur_qualite(nettete, luminosite, 'smartphone')
    return {
        'nettete': round(nettete, 2),
        'luminosite': round(luminosite, 1),
        'part_peau': round(peau, 3),
        'refus_qualite': refus.split(' (')[0] if refus else None,
        'refus_peau': erreur_peau(peau) is not None,
        'hors_domaine': resultat['hors_domaine'],
        'energie': round(resultat['energie'], 3),
    }


def taux(cas, critere):
    return round(sum(map(critere, cas)) / len(cas), 3) if cas else None


def mesures(cas):
    parts = sorted(c['part_peau'] for c in cas)
    return {
        'photos': len(cas),
        'refus_qualite': taux(cas, lambda c: c['refus_qualite'] is not None),
        'refus_trop_sombre': taux(cas, lambda c: c['refus_qualite'] == 'Image trop sombre'),
        'refus_flou': taux(cas, lambda c: c['refus_qualite'] == 'Image trop floue'),
        'refus_peau': taux(cas, lambda c: c['refus_peau']),
        'hors_domaine': taux(cas, lambda c: c['hors_domaine']),
        'luminosite_mediane': sorted(c['luminosite'] for c in cas)[len(cas) // 2] if cas else None,
        'part_peau_mediane': parts[len(parts) // 2] if parts else None,
    }


def main():
    parseur = argparse.ArgumentParser()
    parseur.add_argument('--cache', required=True, type=Path)
    parseur.add_argument('--sortie', required=True, type=Path)
    parseur.add_argument('--par-type', type=int, default=40, help='photos par type de Fitzpatrick')
    parseur.add_argument('--service', default='http://localhost:8001')
    parseur.add_argument('--version', default='efficientnet-b0-v2')
    parseur.add_argument('--graine', type=int, default=42)
    arguments = parseur.parse_args()
    arguments.cache.mkdir(parents=True, exist_ok=True)

    selection = cas_scin(arguments.cache, arguments.par_type, arguments.graine)
    with ThreadPoolExecutor(8) as pool:
        fichiers = list(pool.map(lambda c: telecharger(c, arguments.cache), selection))
    disponibles = [(c, f) for c, f in zip(selection, fichiers, strict=True) if f]
    print(f'{len(disponibles)} photos sur {len(selection)}')
    with ThreadPoolExecutor(4) as pool:
        etapes = list(
            pool.map(
                lambda cf: examiner(cf[1], arguments.service, arguments.version),
                disponibles,
            )
        )

    cas = [
        {'id': c['id'], 'type': c['type'], **e}
        for (c, _), e in zip(disponibles, etapes, strict=True)
    ]
    par_groupe = defaultdict(list)
    for c in cas:
        par_groupe[GROUPES[c['type']]].append(c)
    rapport = {
        'modele': arguments.version,
        'donnees': 'SCIN (Google, CC BY 4.0), type de peau estimé par un dermatologue',
        'global': mesures(cas),
        'par_type_de_peau': {g: mesures(par_groupe[g]) for g in ('I-II', 'III-IV', 'V-VI')},
        'cas': cas,
    }
    arguments.sortie.write_text(json.dumps(rapport, indent=2, ensure_ascii=False), encoding='utf-8')
    for groupe, m in rapport['par_type_de_peau'].items():
        print(groupe, m)


if __name__ == '__main__':
    main()
