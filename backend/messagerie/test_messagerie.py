import pytest
from asgiref.sync import async_to_sync
from channels.db import database_sync_to_async
from channels.testing import WebsocketCommunicator
from rest_framework_simplejwt.tokens import AccessToken

from accounts.models import Role, User
from analyses import services as analyses
from analyses.conftest import CERTAIN, MDP
from audit.models import Action, Trace
from config.asgi import application
from messagerie import services
from messagerie.models import Message, Notification, Sujet

pytestmark = pytest.mark.django_db


def url(analyse, fin=''):
    return f'/api/analyses/{analyse.pk}/conversation/{fin}'


@pytest.fixture
def collegue():
    return User.objects.create_user('collegue@exemple.tn', MDP, role=Role.PRATICIEN)


# API-C01 : le patient écrit sur son analyse ; le praticien chargé est prévenu ; c'est tracé (RM5)
@pytest.mark.api
def test_patient_contacte_son_praticien(patient, praticien, collegue, client_de, nouvelle_analyse):
    analyse = nouvelle_analyse(CERTAIN)
    analyses.affecter(analyse, praticien)

    reponse = client_de(patient).post(
        url(analyse), {'texte': '  La tache a grossi, est-ce grave ?  '}
    )

    assert reponse.status_code == 201
    assert reponse.json()['texte'] == 'La tache a grossi, est-ce grave ?'
    notification = Notification.objects.get(destinataire=praticien, sujet=Sujet.MESSAGE)
    assert notification.lien == f'/espace/revue/{analyse.pk}'
    assert not Notification.objects.filter(destinataire=collegue, sujet=Sujet.MESSAGE).exists()
    assert Trace.objects.filter(utilisateur=patient, action=Action.MESSAGE).count() == 1
    fil = client_de(praticien).get(url(analyse)).json()
    assert [m['texte'] for m in fil['messages']] == ['La tache a grossi, est-ce grave ?']


# API-C02 : RM5, ni un autre patient ni un autre praticien n'y accèdent (404 : rien ne fuit)
@pytest.mark.api
def test_conversation_privee(autre_patient, praticien, collegue, client_de, nouvelle_analyse):
    analyse = nouvelle_analyse(CERTAIN)
    analyses.affecter(analyse, praticien)

    for intrus in (autre_patient, collegue):
        assert client_de(intrus).get(url(analyse)).status_code == 404
        assert client_de(intrus).post(url(analyse), {'texte': 'Bonjour'}).status_code == 404
    assert not Message.objects.exists()


# API-C03 : sans praticien affecté, tous sont prévenus et le premier qui répond prend l'échange
@pytest.mark.api
def test_premier_praticien_qui_repond(patient, praticien, collegue, client_de, nouvelle_analyse):
    analyse = nouvelle_analyse(CERTAIN)
    client_de(patient).post(url(analyse), {'texte': 'Bonjour docteur'})
    assert Notification.objects.filter(sujet=Sujet.MESSAGE).count() == 2

    assert client_de(collegue).post(url(analyse), {'texte': 'Je regarde.'}).status_code == 201
    assert client_de(praticien).get(url(analyse)).status_code == 404
    assert Notification.objects.get(destinataire=patient, sujet=Sujet.MESSAGE).lien == (
        f'/espace/lesions/{analyse.lesion_id}?analyse={analyse.pk}'
    )


# API-C04 : lu par l'autre partie, et sa notification de message passe en lue
@pytest.mark.api
def test_lecture_des_messages(patient, praticien, client_de, nouvelle_analyse):
    analyse = nouvelle_analyse(CERTAIN)
    analyses.affecter(analyse, praticien)
    client_de(patient).post(url(analyse), {'texte': 'Question'})

    assert client_de(patient).post(url(analyse, 'lu/')).json() == {'lus': 0}  # ses propres messages
    assert client_de(praticien).post(url(analyse, 'lu/')).json() == {'lus': 1}
    assert Message.objects.get().lu_le is not None
    message = Notification.objects.get(destinataire=praticien, sujet=Sujet.MESSAGE)
    assert message.lue_le is not None


# API-C05 : message vide ou trop long refusé ; un administrateur n'a pas accès aux échanges
@pytest.mark.api
def test_message_valide(patient, admin, client_de, nouvelle_analyse):
    analyse = nouvelle_analyse(CERTAIN)

    assert client_de(patient).post(url(analyse), {'texte': '   '}).status_code == 400
    assert client_de(patient).post(url(analyse), {'texte': 'x' * 2001}).status_code == 400
    assert client_de(admin).get(url(analyse)).status_code == 404


# API-C06 : la cloche compte les non lues ; avis et affectation notifiés, sans le diagnostic
@pytest.mark.api
def test_cloche(patient, praticien, client_de, nouvelle_analyse):
    analyse = nouvelle_analyse(CERTAIN)
    analyses.affecter(analyse, praticien)
    analyses.valider(analyse, praticien, analyse.classe_predite, 'Exérèse conseillée.')

    cloche = client_de(patient).get('/api/notifications/').json()
    assert cloche['non_lues'] == 1
    avis = cloche['results'][0]
    assert avis['sujet'] == 'avis'
    assert 'Mélanome' not in avis['titre'] + avis['texte']
    assert 'Exérèse' not in avis['titre'] + avis['texte']
    assert client_de(praticien).get('/api/notifications/').json()['results'][0]['sujet'] == (
        'affectation'
    )
    assert client_de(patient).post('/api/notifications/lues/').json() == {'lues': 1}
    assert client_de(patient).get('/api/notifications/').json()['non_lues'] == 0


# WS-01 : le canal temps réel se ferme sans jeton valide, envoyé dans le premier message
@pytest.mark.integration
@pytest.mark.django_db(transaction=True, serialized_rollback=True)
def test_websocket_refuse_sans_jeton(settings):
    settings.ALLOWED_HOSTS = ['localhost']

    async def scenario():
        canal = WebsocketCommunicator(
            application, '/ws/', headers=[(b'origin', b'http://localhost')]
        )
        connecte, _ = await canal.connect()
        assert connecte
        await canal.send_json_to({'type': 'auth', 'jeton': 'faux'})
        fermeture = await canal.receive_output()
        assert fermeture == {'type': 'websocket.close', 'code': 4401}

    async_to_sync(scenario)()


# WS-02 : le patient connecté reçoit en direct la réponse du praticien et sa notification
@pytest.mark.integration
@pytest.mark.django_db(transaction=True, serialized_rollback=True)
def test_websocket_message_en_direct(settings, patient, praticien, nouvelle_analyse):
    settings.ALLOWED_HOSTS = ['localhost']
    analyse = nouvelle_analyse(CERTAIN)
    analyses.affecter(analyse, praticien)

    async def scenario():
        canal = WebsocketCommunicator(
            application, '/ws/', headers=[(b'origin', b'http://localhost')]
        )
        await canal.connect()
        await canal.send_json_to({'type': 'auth', 'jeton': str(AccessToken.for_user(patient))})
        assert await canal.receive_json_from() == {'type': 'pret'}

        await database_sync_to_async(services.envoyer)(analyse, praticien, 'Rien d’inquiétant.')
        recus = [await canal.receive_json_from(timeout=3) for _ in range(2)]

        assert {r['type'] for r in recus} == {'notification', 'message'}
        message = next(r for r in recus if r['type'] == 'message')['message']
        assert message['texte'] == 'Rien d’inquiétant.' and message['role'] == 'praticien'
        await canal.disconnect()

    async_to_sync(scenario)()


# WS-03 : une connexion depuis un autre site est refusée (détournement de WebSocket)
@pytest.mark.integration
@pytest.mark.django_db(transaction=True, serialized_rollback=True)
def test_websocket_autre_origine(settings):
    settings.ALLOWED_HOSTS = ['localhost']

    async def scenario():
        canal = WebsocketCommunicator(
            application, '/ws/', headers=[(b'origin', b'http://pirate.test')]
        )
        connecte, _ = await canal.connect()
        assert not connecte

    async_to_sync(scenario)()


# API-C07 : message non lu depuis 15 min : n8n envoie un e-mail sans le contenu, une seule fois
@pytest.mark.api
def test_message_non_lu_relance_par_n8n(settings, patient, praticien, client_de, nouvelle_analyse):
    from datetime import timedelta

    from django.utils import timezone
    from rest_framework.test import APIClient

    settings.AUTOMATISATION_SECRET = 'secret-n8n'
    n8n = APIClient()
    n8n.credentials(HTTP_AUTHORIZATION='Bearer secret-n8n')
    analyse = nouvelle_analyse(CERTAIN)
    analyses.affecter(analyse, praticien)
    client_de(patient).post(url(analyse), {'texte': 'Message confidentiel'})
    client_de(patient).post(url(analyse), {'texte': 'Deuxième message'})
    a_faire = '/api/automatisation/a-faire/message_non_lu/'
    assert n8n.get(a_faire).json()['elements'] == []  # pas encore 15 min

    Message.objects.update(envoye_le=timezone.now() - timedelta(minutes=20))
    elements = n8n.get(a_faire).json()['elements']
    assert len(elements) == 1  # une série, un e-mail
    assert elements[0]['destinataires'] == [praticien.email]
    assert 'confidentiel' not in elements[0]['texte']
    services.marquer_lus(analyse, praticien)
    assert n8n.get(a_faire).json()['elements'] == []


# API-C08 : la boîte de réception résume chaque échange, le plus récent d'abord, avec les non lus
@pytest.mark.api
def test_boite_de_reception(patient, praticien, collegue, admin, client_de, nouvelle_analyse):
    ancienne, recente, muette = (nouvelle_analyse(CERTAIN) for _ in range(3))
    for analyse in (ancienne, recente, muette):
        analyses.affecter(analyse, praticien)
    client_de(patient).post(url(ancienne), {'texte': 'Première question'})
    client_de(patient).post(url(recente), {'texte': 'Seconde question'})
    client_de(praticien).post(url(recente), {'texte': 'Réponse du médecin'})

    boite = client_de(patient).get('/api/conversations/').json()

    assert [c['analyse'] for c in boite] == [str(recente.pk), str(ancienne.pk)]  # muette : rien
    assert boite[0]['dernier'] == {
        'texte': 'Réponse du médecin',
        'le': boite[0]['dernier']['le'],
        'de_moi': False,
    }
    assert (boite[0]['non_lus'], boite[1]['non_lus']) == (1, 0)
    assert boite[0]['interlocuteur'].startswith('Dr ')
    assert boite[0]['lien'] == f'/espace/lesions/{recente.lesion_id}?analyse={recente.pk}'
    praticien_boite = lambda: client_de(praticien).get('/api/conversations/').json()  # noqa: E731
    assert [c['non_lus'] for c in praticien_boite()] == [1, 1]
    client_de(praticien).post(url(recente, 'lu/'))  # ouvrir la discussion la marque lue
    assert [c['non_lus'] for c in praticien_boite()] == [0, 1]


# API-C09 : RM5, la boîte de réception ne montre rien des échanges des autres
@pytest.mark.api
def test_boite_de_reception_privee(
    patient, autre_patient, praticien, collegue, admin, client_de, nouvelle_analyse
):
    analyse = nouvelle_analyse(CERTAIN)
    analyses.affecter(analyse, praticien)
    client_de(patient).post(url(analyse), {'texte': 'Message privé'})

    for intrus in (autre_patient, collegue, admin):
        assert client_de(intrus).get('/api/conversations/').json() == []


# API-C10 : anti-spam, l'envoi de messages est limité (la lecture ne l'est pas)
@pytest.mark.api
def test_envoi_limite(patient, praticien, client_de, nouvelle_analyse, monkeypatch):
    from django.core.cache import cache
    from rest_framework.throttling import ScopedRateThrottle

    cache.clear()
    monkeypatch.setattr(ScopedRateThrottle, 'THROTTLE_RATES', {'messages': '2/min'})
    analyse = nouvelle_analyse(CERTAIN)
    analyses.affecter(analyse, praticien)
    client = client_de(patient)

    codes = [client.post(url(analyse), {'texte': f'Message {i}'}).status_code for i in range(3)]

    assert codes == [201, 201, 429]
    assert client.get(url(analyse)).status_code == 200


# API-C11 : Redis lent ne retient pas la réponse ; l'échec est compté pour l'alerte Prometheus
@pytest.mark.api
def test_diffusion_bornee_si_redis_lent(
    patient, praticien, client_de, nouvelle_analyse, monkeypatch, django_capture_on_commit_callbacks
):
    import asyncio
    import time

    class CoucheBloquee:
        async def group_send(self, groupe, message):
            await asyncio.sleep(10)

    monkeypatch.setattr(services, 'get_channel_layer', CoucheBloquee)
    analyse = nouvelle_analyse(CERTAIN)
    analyses.affecter(analyse, praticien)
    avant = services.ECHECS_DIFFUSION._value.get()

    debut = time.perf_counter()
    with django_capture_on_commit_callbacks(execute=True):
        reponse = client_de(patient).post(url(analyse), {'texte': 'Bonjour'})
    duree = time.perf_counter() - debut

    assert reponse.status_code == 201
    assert Message.objects.filter(
        texte='Bonjour'
    ).exists()  # la donnée est en base quoi qu'il arrive
    assert duree < services.DELAI_DIFFUSION * 3
    assert services.ECHECS_DIFFUSION._value.get() > avant


# INT-C01 : non-régression du 18/11/2026, une attente sur Redis plus longue que le cycle de 5 s
# de channels-redis rend le message au lieu de tomber en TimeoutError (redis-py figé en 5.2.1)
@pytest.mark.integration
def test_couche_redis_attente_longue(settings):
    import asyncio

    import redis
    from channels_redis.core import RedisChannelLayer

    if not settings.REDIS_URL:
        pytest.skip('REDIS_URL non défini')
    try:
        redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=1).ping()
    except redis.RedisError:
        pytest.skip('Redis injoignable')

    async def scenario():
        couche = RedisChannelLayer(hosts=settings.CHANNEL_LAYERS['default']['CONFIG']['hosts'])
        canal = await couche.new_channel()

        async def plus_tard():
            await asyncio.sleep(couche.brpop_timeout + 1.5)
            await couche.send(canal, {'type': 'test', 'n': 1})

        tache = asyncio.create_task(plus_tard())
        try:
            return await asyncio.wait_for(couche.receive(canal), couche.brpop_timeout + 5)
        finally:
            await tache  # pas de flush() : il viderait aussi le Redis du serveur en cours

    assert async_to_sync(scenario)() == {'type': 'test', 'n': 1}
