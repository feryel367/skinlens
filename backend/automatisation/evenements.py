"""Événements envoyés à n8n, signés en HMAC-SHA256 (en-tête X-SkinLens-Signature).

Envoyés après le commit, dans un thread : si n8n tombe, rien n'échoue côté utilisateur.
"""

import hashlib
import hmac
import json
import logging
import threading

import requests
from django.conf import settings
from django.db import transaction

from automatisation import messages

journal = logging.getLogger(__name__)
DELAI = 3  # secondes


def corps_signe(donnees):
    # Séparateurs compacts et accents tels quels : n8n retrouve exactement les mêmes octets
    # avec JSON.stringify, et donc la même signature.
    corps = json.dumps(donnees, ensure_ascii=False, separators=(',', ':')).encode()
    signature = hmac.new(settings.AUTOMATISATION_SECRET.encode(), corps, hashlib.sha256).hexdigest()
    return corps, signature


def poster(corps, signature):
    try:
        requests.post(
            settings.N8N_WEBHOOK_URL,
            data=corps,
            headers={'Content-Type': 'application/json', 'X-SkinLens-Signature': signature},
            timeout=DELAI,
        ).raise_for_status()
    except requests.RequestException as erreur:
        # Rien n'est perdu : les tâches planifiées de n8n rattrapent les analyses en attente.
        journal.warning('Événement non transmis à n8n : %s', erreur)


def lancer(fonction, *arguments):
    threading.Thread(target=fonction, args=arguments, daemon=True).start()


def publier(evenement, element):
    if not (settings.N8N_WEBHOOK_URL and settings.AUTOMATISATION_SECRET):
        return
    corps, signature = corps_signe({'evenement': evenement, **element})
    transaction.on_commit(lambda: lancer(poster, corps, signature))


def analyse_soumise(analyse):
    """Point de départ du parcours : n8n demande l'analyse au modèle (via Django)."""
    publier('analyse.soumise', {'analyse': str(analyse.pk)})


def analyse_analysee(analyse):
    """n8n affecte l'analyse au praticien le moins chargé, puis le prévient."""
    publier('analyse.analysee', {'analyse': str(analyse.pk)})


def analyse_validee(analyse):
    publier('analyse.validee', messages.avis_disponible(analyse))
