"""Test de charge (ISO 25010, efficacité de performance).

Lancer avec l'application démarrée et les données de démo :
    locust -f perf/locustfile.py --headless -u 20 -r 5 -t 1m --host http://127.0.0.1:8000 \
           --html docs/qualite/rapports/locust.html

Profil : 20 utilisateurs simultanés, praticiens et patients, sur les écrans les plus utilisés.
Critères de sortie : 0 % d'erreur, 95e percentile < 500 ms pour la consultation,
< 2 s pour une prédiction (envoi d'image).
"""

import os
from io import BytesIO

from locust import HttpUser, between, task
from PIL import Image, ImageDraw, ImageFilter

MDP = os.environ.get('SKINLENS_MDP_DEMO', 'Lentille-derme-42')
# Un jeton par compte, partagé : la connexion est limitée à 20 tentatives par minute
# (protection contre la force brute), ce test mesure la charge, pas la connexion.
JETONS = {}


def photo():
    """Une tache brune sur fond de peau : passe le contrôle qualité (RM3)."""
    image = Image.new('RGB', (480, 480), (214, 176, 150))
    ImageDraw.Draw(image).ellipse((150, 160, 330, 310), fill=(92, 52, 34))
    image = Image.blend(image, Image.effect_noise((480, 480), 25).convert('RGB'), 0.12)
    tampon = BytesIO()
    image.filter(ImageFilter.GaussianBlur(1.5)).save(tampon, 'JPEG', quality=90)
    return tampon.getvalue()


class Utilisateur(HttpUser):
    abstract = True
    email = None

    def on_start(self):
        if self.email not in JETONS:
            identifiants = {'email': self.email, 'password': MDP}
            reponse = self.client.post('/api/auth/connexion/', json=identifiants, name='connexion')
            JETONS[self.email] = reponse.json()['access']
        self.client.headers['Authorization'] = f'Bearer {JETONS[self.email]}'


class Praticien(Utilisateur):
    weight = 1
    wait_time = between(1, 3)
    email = 'leila.bensalah@demo.skinlens.tn'

    @task(3)
    def file_de_revue(self):
        self.client.get(
            '/api/revue/analyses/?statut=analysee&ordering=-est_incertaine,cree_le',
            name='file de revue',
        )

    @task(2)
    def statistiques(self):
        self.client.get('/api/revue/statistiques/', name='statistiques praticien')

    @task(1)
    def historique(self):
        self.client.get('/api/revue/analyses/?q=sara', name='recherche praticien')


class Patient(Utilisateur):
    weight = 2
    wait_time = between(1, 4)
    email = 'sara.mejri@demo.skinlens.tn'

    def on_start(self):
        super().on_start()
        lesions = self.client.get('/api/lesions/', name='mes lésions').json()['results']
        self.lesion = lesions[0]['id']
        self.image = photo()

    @task(4)
    def historique(self):
        self.client.get('/api/analyses/', name='historique patient')

    @task(2)
    def lesions(self):
        self.client.get('/api/lesions/', name='mes lésions')

    @task(1)
    def envoyer_une_image(self):
        self.client.post(
            f'/api/lesions/{self.lesion}/analyses/',
            files={'image': ('lesion.jpg', self.image, 'image/jpeg')},
            data={'type_image': 'smartphone'},
            name='envoi + prédiction',
        )
