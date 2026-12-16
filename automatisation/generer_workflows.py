"""Génère les 2 workflows n8n de SkinLens (format d'import de n8n 1.x).

python generer_workflows.py workflows
"""

import itertools
import json
import sys
import uuid
from pathlib import Path

SORTIE = Path(sys.argv[1])
SMTP = {'smtp': {'id': 'skinlensMailpit1', 'name': 'Mailpit (démonstration)'}}
API = '={{ $env.SKINLENS_API }}/api/automatisation'
AUTH = {'parameters': [{'name': 'Authorization', 'value': '=Bearer {{ $env.SKINLENS_SECRET }}'}]}
EXPEDITEUR = 'SkinLens <notifications@skinlens.tn>'
SIGNATURE = '-- \nSkinLens, aide au triage des lésions cutanées. Message automatique.'


def noeud(nom, type_, version, parametres, x, y, **extra):
    return {
        'parameters': parametres,
        'id': str(uuid.uuid4()),
        'name': nom,
        'type': type_,
        'typeVersion': version,
        'position': [x, y],
        **extra,
    }


def lier(liens, *chaine):
    """Ajoute une chaîne de connexions. (nom, i) part de la sortie i d'un IF ou d'un Switch."""
    for a, b in itertools.pairwise(chaine):
        nom, i = a if isinstance(a, tuple) else (a, 0)
        sorties = liens.setdefault(nom, {'main': []})['main']
        while len(sorties) <= i:
            sorties.append([])
        sorties[i].append({'node': b, 'type': 'main', 'index': 0})


def condition(gauche, operation, droite=None, type_='number'):
    c = {
        'id': str(uuid.uuid4()),
        'leftValue': gauche,
        'operator': {'type': type_, 'operation': operation},
    }
    if droite is None:
        c['operator']['singleValue'] = True
    else:
        c['rightValue'] = droite
    return c


def regle(cond):
    options = {'caseSensitive': True, 'leftValue': '', 'typeValidation': 'loose'}
    return {'options': options, 'conditions': [cond], 'combinator': 'and'}


def si(nom, cond, x, y):
    return noeud(nom, 'n8n-nodes-base.if', 2, {'conditions': regle(cond), 'options': {}}, x, y)


def aiguillage(nom, valeur, cas, x, y):
    regles = [
        {
            'conditions': regle(condition(valeur, 'equals', attendu, 'string')),
            'renameOutput': True,
            'outputKey': sortie,
        }
        for attendu, sortie in cas
    ]
    return noeud(
        nom, 'n8n-nodes-base.switch', 3.2, {'rules': {'values': regles}, 'options': {}}, x, y
    )


def http(nom, methode, url, x, y, corps=None):
    p = {
        'method': methode,
        'url': url,
        'sendHeaders': True,
        'headerParameters': AUTH,
        'options': {
            'response': {'response': {'fullResponse': True, 'neverError': True}},
            'timeout': 15000,
        },
    }
    if corps:
        p.update(sendBody=True, specifyBody='json', jsonBody=corps)
    return noeud(nom, 'n8n-nodes-base.httpRequest', 4.2, p, x, y)


def un_par_un(nom, x, y):
    parametres = {'fieldToSplitOut': 'body.elements', 'options': {}}
    return noeud(nom, 'n8n-nodes-base.splitOut', 1, parametres, x, y)


def note(texte, x, y, largeur, hauteur):
    parametres = {'content': texte, 'height': hauteur, 'width': largeur}
    return noeud(f'Note {uuid.uuid4().hex[:6]}', 'n8n-nodes-base.stickyNote', 1, parametres, x, y)


def envoi(source, x, y):
    """Une seule chaîne d'envoi par workflow : réserver chez Django, puis envoyer si 201.

    Django refuse une deuxième réservation (409) : un e-mail ne part jamais deux fois.
    """
    message = f"$('{source}').item.json"
    noeuds = [
        http(
            'Réserver',
            'POST',
            f'{API}/notifications/',
            x,
            y,
            corps='={{ JSON.stringify({ type: $json.type, cle: $json.cle, '
            'destinataires: $json.destinataires, sujet: $json.sujet }) }}',
        ),
        si('Pas encore parti ?', condition('={{ $json.statusCode }}', 'equals', 201), x + 220, y),
        noeud(
            'E-mail',
            'n8n-nodes-base.emailSend',
            2.1,
            {
                'fromEmail': EXPEDITEUR,
                'toEmail': f"={{{{ {message}.destinataires.join(', ') }}}}",
                'subject': f'={{{{ {message}.sujet }}}}',
                'emailFormat': 'text',
                'text': f'={{{{ {message}.texte }}}}\n\n{{{{ {message}.lien }}}}\n\n{SIGNATURE}',
                'options': {'appendAttribution': False},
            },
            x + 440,
            y,
            credentials=SMTP,
        ),
    ]
    liens = {}
    lier(liens, source, 'Réserver', 'Pas encore parti ?', 'E-mail')
    return noeuds, liens


def workflow(id_, nom, noeuds, liens):
    return {
        'id': id_,
        'name': nom,
        'nodes': noeuds,
        'connections': liens,
        'active': False,
        'settings': {'executionOrder': 'v1', 'timezone': 'Africa/Tunis'},
        'pinData': {},
        'tags': [],
    }


def avec_envoi(noeuds, liens, source, x, y):
    noeuds_envoi, liens_envoi = envoi(source, x, y)
    for nom, sorties in liens_envoi.items():
        liens.setdefault(nom, {'main': []})['main'] += sorties['main']
    return noeuds + noeuds_envoi


EVENEMENT = "$('Lire l’événement').item.json"
liens = {}
noeuds = [
    note(
        '## 1. Parcours d’une analyse\n'
        '**Soumise** (le patient envoie une photo) : le modèle l’analyse ; en panne, nouvel essai '
        'après 1 min, puis le workflow 2 relance toutes les 10 min.\n'
        '**Analysée** : confiée au praticien le moins chargé ; mélanome suspecté ou doute : '
        'e-mail immédiat.\n'
        '**Validée** : le patient est prévenu, sans le diagnostic.\n'
        'Événements signés HMAC-SHA256 : un faux est rejeté.',
        -40,
        -520,
        760,
        220,
    ),
    noeud(
        'Événement de Django',
        'n8n-nodes-base.webhook',
        2,
        {'httpMethod': 'POST', 'path': 'skinlens', 'responseMode': 'onReceived', 'options': {}},
        0,
        0,
        webhookId='4f2b7c1e-6a51-4d6b-9a3e-2c8f0d5b7a91',
    ),
    noeud(
        'Signature attendue',
        'n8n-nodes-base.crypto',
        1,
        {
            'action': 'hmac',
            'type': 'SHA256',
            'value': '={{ JSON.stringify($json.body) }}',
            'dataPropertyName': 'signature_attendue',
            'secret': '={{ $env.SKINLENS_SECRET }}',
            'encoding': 'hex',
        },
        220,
        0,
    ),
    si(
        'Signature valide ?',
        condition(
            "={{ $json.headers['x-skinlens-signature'] }}",
            'equals',
            '={{ $json.signature_attendue }}',
            'string',
        ),
        440,
        0,
    ),
    noeud(
        'Rejeter',
        'n8n-nodes-base.stopAndError',
        1,
        {'errorMessage': 'Signature invalide.'},
        660,
        180,
    ),
    noeud(
        'Lire l’événement',
        'n8n-nodes-base.set',
        3.4,
        {'mode': 'raw', 'jsonOutput': '={{ JSON.stringify($json.body) }}', 'options': {}},
        660,
        0,
    ),
    aiguillage(
        'Étape',
        '={{ $json.evenement }}',
        [
            ('analyse.soumise', 'Soumise'),
            ('analyse.analysee', 'Analysée'),
            ('analyse.validee', 'Validée'),
        ],
        880,
        0,
    ),
    http('Analyser', 'POST', f'{API}/analyses/{{{{ $json.analyse }}}}/analyser/', 1120, -260),
    si('Modèle en panne ?', condition('={{ $json.statusCode }}', 'gte', 500), 1340, -260),
    noeud(
        'Attendre 1 min',
        'n8n-nodes-base.wait',
        1.1,
        {'amount': 1, 'unit': 'minutes'},
        1560,
        -260,
        webhookId='9b0e3c52-1d7f-4c1e-8f43-6a2d9e7b1c08',
    ),
    http(
        'Nouvel essai',
        'POST',
        f'{API}/analyses/{{{{ {EVENEMENT}.analyse }}}}/analyser/',
        1780,
        -260,
    ),
    http('Affecter', 'POST', f'{API}/analyses/{{{{ $json.analyse }}}}/affecter/', 1120, -40),
    si(
        'Prioritaire ?',
        condition('={{ $json.body.prioritaire }}', 'true', type_='boolean'),
        1340,
        -40,
    ),
    noeud(
        'Message au praticien',
        'n8n-nodes-base.set',
        3.4,
        {'mode': 'raw', 'jsonOutput': '={{ JSON.stringify($json.body) }}', 'options': {}},
        1560,
        -40,
    ),
    noeud('Message à envoyer', 'n8n-nodes-base.noOp', 1, {}, 1780, 120),
]
lier(
    liens,
    'Événement de Django',
    'Signature attendue',
    'Signature valide ?',
    'Lire l’événement',
    'Étape',
    'Analyser',
    'Modèle en panne ?',
    'Attendre 1 min',
    'Nouvel essai',
)
lier(liens, ('Signature valide ?', 1), 'Rejeter')
lier(liens, ('Étape', 1), 'Affecter', 'Prioritaire ?', 'Message au praticien', 'Message à envoyer')
lier(liens, ('Étape', 2), 'Message à envoyer')
noeuds = avec_envoi(noeuds, liens, 'Message à envoyer', 2000, 120)
PARCOURS = workflow('skinlensEvenemt1', 'SkinLens · 1. Parcours d’une analyse', noeuds, liens)

liens = {}
noeuds = [
    note(
        '## 2. Suivi (toutes les 10 min)\n'
        '**Analyses bloquées** (modèle en panne) : nouvel essai.\n'
        '**E-mails planifiés**, calculés par Django : rappel au praticien à 24 h sans avis, '
        'escalade à l’administrateur à 48 h, message non lu depuis 15 min (sans son contenu).',
        -40,
        -360,
        700,
        180,
    ),
    noeud(
        'Toutes les 10 min',
        'n8n-nodes-base.scheduleTrigger',
        1.2,
        {'rule': {'interval': [{'field': 'minutes', 'minutesInterval': 10}]}},
        0,
        0,
    ),
    noeud('Lancer maintenant', 'n8n-nodes-base.manualTrigger', 1, {}, 0, 180),
    http('Analyses bloquées', 'GET', f'{API}/a-faire/bloquee/', 240, -100),
    un_par_un('Une par une', 460, -100),
    http('Relancer', 'POST', f'{API}/analyses/{{{{ $json.analyse }}}}/analyser/', 680, -100),
    http('E-mails planifiés', 'GET', f'{API}/a-faire/', 240, 120),
    un_par_un('Un par un', 460, 120),
]
for declencheur in ('Toutes les 10 min', 'Lancer maintenant'):
    lier(liens, declencheur, 'Analyses bloquées', 'Une par une', 'Relancer')
    lier(liens, declencheur, 'E-mails planifiés', 'Un par un')
noeuds = avec_envoi(noeuds, liens, 'Un par un', 680, 120)
SUIVI = workflow('skinlensSuivi001', 'SkinLens · 2. Suivi des délais', noeuds, liens)

for ancien in SORTIE.glob('*.json'):
    ancien.unlink()
for fichier, wf in (('1-parcours.json', PARCOURS), ('2-suivi.json', SUIVI)):
    (SORTIE / fichier).write_text(
        json.dumps(wf, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'
    )
    utiles = [n for n in wf['nodes'] if n['type'] != 'n8n-nodes-base.stickyNote']
    print(fichier, '·', wf['name'], '·', len(utiles), 'nœuds')
