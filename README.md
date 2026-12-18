# SkinLens

**Aide au triage des lésions cutanées : un modèle de deep learning propose, un praticien décide.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-ONNX-EE4C2C?logo=pytorch&logoColor=white)
![Django](https://img.shields.io/badge/Django-6-092E20?logo=django&logoColor=white)
![React](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)
![Kubernetes](https://img.shields.io/badge/Kubernetes-Helm-326CE5?logo=kubernetes&logoColor=white)

Le patient envoie la photo d'une lésion. Le modèle la classe parmi sept catégories et montre où il a
regardé. Un praticien confirme ou corrige chaque résultat.

> Projet étudiant. SkinLens n'est pas un dispositif médical et ne pose pas de diagnostic.

![AI Analysis Lab : scores des sept classes et carte d'attention](.github/images/lab-ia.jpg)

## Ce que le projet met en œuvre

| Domaine | Réalisé |
|---|---|
| **Deep learning** | EfficientNet-B0 affiné sur 19 759 images, calibration, seuil dédié au mélanome, détection des images hors domaine, carte d'attention |
| **Backend** | API Django REST en couches, trois rôles, cycle de vie contrôlé de chaque analyse, messagerie en temps réel (WebSocket), journal d'audit non modifiable |
| **Sécurité** | Protections alignées sur l'[OWASP Top 10](#sécurité--owasp-top-10), Argon2id, JWT de 15 minutes et cookie HttpOnly, accès filtré par propriétaire, limitation de débit, export et suppression des données personnelles |
| **Qualité** | 423 tests automatisés, 96 % de couverture du backend, parcours de bout en bout, accessibilité (axe-core), SAST (Bandit), SCA (pip-audit, npm audit) et DAST (OWASP ZAP) |
| **DevOps** | Images Docker, chart Helm, sondes, mise à l'échelle de 1 à 3 pods, retour arrière, Prometheus, Grafana et Alertmanager |
| **Automatisation** | Deux workflows n8n à événements signés (HMAC) : analyse, affectation au praticien, relances, e-mails envoyés une seule fois |

## Architecture

```mermaid
flowchart LR
    U["Patient, praticien, admin"] --> F["React"]
    F -->|REST et WebSocket| B["Django REST"]
    B --> P[("PostgreSQL")]
    B --> R[("Redis")]
    B <-->|événements signés| N["n8n"]
    N --> M["E-mails"]
    B --> I["FastAPI et ONNX Runtime"]
    S["Prometheus"] -.->|lit les métriques| B
    S -.-> I
    S -.-> N
    S --> G["Grafana et Alertmanager"]
```

## Sécurité : OWASP Top 10

Principales protections, classées selon l'édition 2025 :

| Risque | Dans SkinLens |
|---|---|
| **A01** Contrôle d'accès | Trois rôles, données filtrées par propriétaire : la ressource d'un autre patient répond 404 |
| **A02** Configuration | CSP, HSTS en production, cookies `Secure` et `HttpOnly`, conteneurs sans compte root |
| **A03** Dépendances | `pip-audit` et `npm audit` à chaque push |
| **A04** Cryptographie | Mots de passe hachés avec Argon2id |
| **A05** Injection | ORM Django, entrées validées par les serializers |
| **A07** Authentification | JWT de 15 minutes, limitation de débit, règles de mot de passe |
| **A08** Intégrité | Événements signés (HMAC-SHA256) entre Django et n8n |
| **A09** Journalisation et alertes | Journal d'audit non modifiable, alertes Prometheus |
| **A10** Cas d'erreur | Une entrée invalide donne une erreur 400 générique, sans détail interne |

L'API a été attaquée par **OWASP ZAP** en scan actif authentifié (praticien et patient) : aucune alerte
de niveau élevé. Le scan a révélé une erreur 500 sur un caractère NUL, corrigée et couverte par un test.

## Résultats du modèle

Version en service : EfficientNet-B0 v2, 4 millions de paramètres, 15 Mo. Les images de test n'ont
servi à aucun réglage, et aucune lésion n'est à la fois en entraînement et en test.

| Mesure | Dermoscopie (3 634 images) | Smartphone (334 images) |
|---|---|---|
| AUC macro | **0,94** | **0,94** |
| Mélanomes détectés (sensibilité) | **82 %** | 62 % (8 sur 13) |
| Balanced accuracy | 62 % | 73 % |
| Exactitude | 61 % | 76 % |

L'exactitude est basse par choix : un réglage dédié au mélanome fait passer sa détection de 60 % à
82 %, au prix de fausses alertes que le praticien écarte.

![Page Modèles IA : comparaison des versions et matrice de confusion](.github/images/modeles.jpg)

## Démarrage

En local (Python 3.12, Node.js 20, PostgreSQL), après avoir copié chaque `.env.example`
(vers `.env` pour le backend, `.env.local` pour le frontend) et rempli les valeurs :

```bash
cd backend && pip install -r requirements-dev.txt && python manage.py migrate && python manage.py runserver
cd frontend && npm ci && npm run dev    # dans un second terminal : http://localhost:5173
```

Sur Kubernetes (minikube, Helm, Docker), une fois les fichiers `.env` remplis :

```bash
minikube start --driver=docker --cpus=4 --memory=4096 --addons=ingress,metrics-server
bash kubernetes/deployer.sh
bash kubernetes/verifier.sh
```

Les poids du modèle ne sont pas dans le dépôt. En local, un moteur simulé les remplace et l'interface
le signale. Sur Kubernetes, ils sont nécessaires dans `inference/modeles/efficientnet-b0-v2/`.

## Tests

| Suite | Tests | Dossier | Commande |
|---|---|---|---|
| Backend | 327 | `backend/` | `pytest --cov` |
| Frontend | 56 | `frontend/` | `npm test` |
| Entraînement | 21 | `ml/` | `pytest` |
| Service d'inférence | 19 | `inference/` | `pytest` |

S'y ajoutent les parcours dans un vrai navigateur (`e2e/`) et le test de charge (`perf/`).

## Structure

```
backend/          API Django REST
frontend/         interface React (Vite)
ml/               entraînement du modèle (PyTorch, Kaggle)
inference/        service FastAPI et ONNX Runtime
automatisation/   workflows n8n
supervision/      Prometheus, Grafana, Alertmanager
kubernetes/       chart Helm et scripts de déploiement
e2e/, perf/       tests de bout en bout et de charge
```

## Limites connues

- Trop peu de mélanomes sur smartphone (13 en test) pour conclure dans ce domaine.
- Justesse du diagnostic non mesurée selon le type de peau, faute de données publiques suffisantes.
- Déploiement vérifié sur un cluster local (minikube), pas chez un hébergeur.

## Auteure et sources

**Feryel Saadaoui**, ING-5 GLSI, TEK-UP.

Données : HAM10000, ISIC 2019, PAD-UFES-20 et SCIN, chacune sous sa propre licence.
Image de lésion affichée : ISIC_0036026, MILK study team, ISIC Archive, CC BY-NC.
