"""Génère le tableau de bord Grafana de SkinLens (python generer_tableaux.py grafana/tableaux)."""

import json
import sys
from pathlib import Path

SOURCE = {'type': 'prometheus', 'uid': 'prometheus'}
VERT, ORANGE, ROUGE, BLEU = 'green', 'orange', 'red', 'blue'
P95_DJANGO = (
    'histogram_quantile({q}, sum by (le) '
    '(rate(django_http_requests_latency_seconds_by_view_method_bucket[$__rate_interval])))'
)

REPONSES = 'django_http_responses_total_by_status_total'
ERREURS_5XX = (
    f'(sum(increase({REPONSES}{{status=~"5.."}}[$__range])) or vector(0))'
    f' / clamp_min(sum(increase({REPONSES}[$__range])), 1)'
)
PAR_CODE = (
    f'sum by (classe) (label_replace(rate({REPONSES}[$__rate_interval]),'
    ' "classe", "${1}xx", "status", "(.).."))'
)
P95_MODELE = (
    'histogram_quantile(0.95, sum by (le) '
    '(rate(skinlens_inference_duree_secondes_bucket[$__rate_interval])))'
)


class Tableau:
    def __init__(self, uid, titre, description):
        self.uid, self.titre, self.description = uid, titre, description
        self.panneaux, self.y = [], 0

    def ajouter(self, panneau, x, w, h):
        panneau.update(id=len(self.panneaux) + 1, gridPos={'x': x, 'y': self.y, 'w': w, 'h': h})
        self.panneaux.append(panneau)

    def ligne(self, titre, *panneaux, h=8):
        """Une rangée : un titre, puis des panneaux (largeurs en 24e) côte à côte."""
        self.ajouter({'type': 'row', 'title': titre, 'collapsed': False, 'panels': []}, 0, 24, 1)
        self.y += 1
        x = 0
        for largeur, panneau in panneaux:
            self.ajouter(panneau, x, largeur, h)
            x += largeur
        self.y += h

    def json(self):
        return {
            'uid': self.uid,
            'title': self.titre,
            'description': self.description,
            'tags': ['skinlens'],
            'timezone': 'browser',
            'schemaVersion': 39,
            'version': 1,
            'editable': False,
            'refresh': '15s',
            'time': {'from': 'now-6h', 'to': 'now'},
            'templating': {'list': []},
            'annotations': {'list': []},
            'panels': self.panneaux,
        }


def cibles(*requetes, instant=False):
    return [
        {
            'refId': chr(65 + i),
            'expr': expr,
            'legendFormat': legende,
            'instant': instant,
            'range': not instant,
        }
        for i, (expr, legende) in enumerate(requetes)
    ]


def seuils(*paliers):
    """paliers : (couleur, valeur) ; le premier n'a pas de valeur (base)."""
    etapes = [{'color': paliers[0], 'value': None}]
    etapes += [{'color': couleur, 'value': valeur} for couleur, valeur in paliers[1:]]
    return {'mode': 'absolute', 'steps': etapes}


def stat(
    titre,
    description,
    *requetes,
    unite='short',
    paliers=(BLEU,),
    correspondances=None,
    decimales=None,
    texte=None,
):
    defauts = {'unit': unite, 'thresholds': seuils(*paliers), 'color': {'mode': 'thresholds'}}
    if correspondances:
        defauts['mappings'] = correspondances
    if decimales is not None:
        defauts['decimals'] = decimales
    return {
        'type': 'stat',
        'title': titre,
        'description': description,
        'datasource': SOURCE,
        'targets': cibles(*requetes, instant=True),
        'fieldConfig': {'defaults': defauts, 'overrides': []},
        'options': {
            'reduceOptions': {'calcs': ['lastNotNull'], 'fields': '', 'values': False},
            'colorMode': 'background',
            'graphMode': 'none',
            'textMode': texte
            or ('value_and_name' if len(requetes) > 1 or '{{' in requetes[0][1] else 'value'),
            'justifyMode': 'center',
        },
    }


def courbe(titre, description, *requetes, unite='short', empile=False, min_=None, max_=None):
    defauts = {
        'unit': unite,
        'color': {'mode': 'palette-classic'},
        'custom': {
            'drawStyle': 'line',
            'lineWidth': 2,
            'fillOpacity': 25 if empile else 8,
            'showPoints': 'never',
            'stacking': {'mode': 'normal' if empile else 'none', 'group': 'A'},
            'spanNulls': True,
        },
    }
    if min_ is not None:
        defauts['min'] = min_
    if max_ is not None:
        defauts['max'] = max_
    return {
        'type': 'timeseries',
        'title': titre,
        'description': description,
        'datasource': SOURCE,
        'targets': cibles(*requetes),
        'fieldConfig': {'defaults': defauts, 'overrides': []},
        'options': {
            'legend': {'displayMode': 'list', 'placement': 'bottom', 'showLegend': True},
            'tooltip': {'mode': 'multi', 'sort': 'desc'},
        },
    }


def jauge(titre, description, expr, paliers, unite='percentunit', max_=1):
    return {
        'type': 'gauge',
        'title': titre,
        'description': description,
        'datasource': SOURCE,
        'targets': cibles((expr, ''), instant=True),
        'fieldConfig': {
            'defaults': {'unit': unite, 'min': 0, 'max': max_, 'thresholds': seuils(*paliers)},
            'overrides': [],
        },
        'options': {
            'reduceOptions': {'calcs': ['lastNotNull'], 'fields': '', 'values': False},
            'showThresholdMarkers': True,
        },
    }


def camembert(titre, description, expr, legende):
    return {
        'type': 'piechart',
        'title': titre,
        'description': description,
        'datasource': SOURCE,
        'targets': cibles((expr, legende), instant=True),
        'fieldConfig': {
            'defaults': {'unit': 'short', 'color': {'mode': 'palette-classic'}},
            'overrides': [],
        },
        'options': {
            'reduceOptions': {'calcs': ['lastNotNull'], 'fields': '', 'values': False},
            'pieType': 'donut',
            'legend': {
                'displayMode': 'table',
                'placement': 'right',
                'values': ['value', 'percent'],
            },
            'tooltip': {'mode': 'single'},
        },
    }


EN_LIGNE = [
    {
        'type': 'value',
        'options': {
            '0': {'text': 'Hors ligne', 'color': ROUGE, 'index': 0},
            '1': {'text': 'En ligne', 'color': VERT, 'index': 1},
        },
    }
]


def en_ligne(titre, description, job):
    return stat(
        titre,
        description,
        (f'up{{job="{job}"}}', ''),
        paliers=(ROUGE, (VERT, 1)),
        correspondances=EN_LIGNE,
    )


tableau = Tableau(
    'skinlens',
    'SkinLens',
    'Les services répondent-ils, vite et sans erreur ? Le modèle et les praticiens suivent-ils ?',
)
tableau.ligne(
    'Services',
    (6, en_ligne('API Django', 'Prometheus joint-il le service ?', 'django')),
    (6, en_ligne('Modèle IA', 'Service d’inférence FastAPI + ONNX', 'inference')),
    (6, en_ligne('Automatisation n8n', 'Orchestration du parcours', 'n8n')),
    (
        6,
        stat(
            'Erreurs serveur (5xx)',
            'Part des réponses en erreur serveur sur la période. Alerte au-delà de 5 %.',
            (
                ERREURS_5XX,
                '',
            ),
            unite='percentunit',
            paliers=(VERT, (ORANGE, 0.01), (ROUGE, 0.05)),
            decimales=2,
        ),
    ),
    h=4,
)
tableau.ligne(
    'Trafic et rapidité',
    (
        12,
        courbe(
            'Requêtes par seconde, par code de réponse',
            '2xx : réussies, 4xx : refusées (droits, validation), 5xx : erreurs serveur.',
            (
                PAR_CODE,
                '{{classe}}',
            ),
            unite='reqps',
            empile=True,
        ),
    ),
    (
        12,
        courbe(
            'Temps de réponse (p95)',
            '95 % des requêtes répondent plus vite. Objectifs : API < 1 s, modèle < 2 s.',
            (P95_DJANGO.format(q=0.95), 'API Django'),
            (
                P95_MODELE,
                'Modèle IA',
            ),
            unite='s',
            min_=0,
        ),
    ),
)
tableau.ligne(
    'Praticiens et modèle',
    (
        5,
        stat(
            'En attente d’avis',
            'Analyses passées par le modèle, sans avis du praticien',
            ('skinlens_file_attente', ''),
        ),
    ),
    (
        5,
        stat(
            'Au-delà de 48 h',
            'Délai dépassé : n8n prévient l’administrateur',
            ('skinlens_file_hors_delai', ''),
            paliers=(VERT, (ROUGE, 1)),
        ),
    ),
    (
        6,
        jauge(
            'Accord modèle et praticiens (7 j)',
            'Part des avis qui confirment le modèle. Sous 80 % : dérive.',
            'skinlens_accord_modele_praticiens_7j',
            (ROUGE, (ORANGE, 0.6), (VERT, 0.8)),
        ),
    ),
    (
        8,
        camembert(
            'Classes prédites',
            'Classes retenues par le modèle depuis le démarrage du service',
            'sum by (classe) (skinlens_inference_predictions_total)',
            '{{classe}}',
        ),
    ),
)

sortie = Path(sys.argv[1])
for ancien in sortie.glob('*.json'):
    ancien.unlink()
(sortie / 'skinlens.json').write_text(
    json.dumps(tableau.json(), ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
)
utiles = [p for p in tableau.panneaux if p['type'] != 'row']
print('skinlens.json', len(utiles), 'panneaux')
