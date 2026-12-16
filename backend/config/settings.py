"""Réglages Django de SkinLens."""

from datetime import timedelta
from pathlib import Path

import environ
from django.utils.csp import CSP

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / '.env')

# Pas de valeur par défaut : si une variable manque, Django refuse de démarrer.
SECRET_KEY = env('DJANGO_SECRET_KEY')
DEBUG = env.bool('DJANGO_DEBUG')
ALLOWED_HOSTS = env.list('DJANGO_ALLOWED_HOSTS')
# Derrière un proxy HTTPS (Ingress Kubernetes) : origine du navigateur acceptée.
CSRF_TRUSTED_ORIGINS = env.list('DJANGO_CSRF_TRUSTED_ORIGINS', default=[])


# Application definition

INSTALLED_APPS = [
    'daphne',  # runserver en ASGI : HTTP et WebSocket
    # Thème de l'administration : doit précéder django.contrib.admin pour remplacer ses gabarits.
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'accounts',
    'analyses',
    'audit',
    'automatisation',
    'channels',
    'messagerie',
]

AUTH_USER_MODEL = 'accounts.User'

# Tout endpoint exige un compte, sauf exception écrite explicitement.
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'accounts.authentication.ClerkAuthentication',
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_THROTTLE_RATES': {'auth': '20/min', 'messages': '30/min', 'export': '10/hour'},
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    # Changer le mot de passe rend les anciens jetons invalides.
    # Faux positif Bandit B105 : réglage booléen, pas un mot de passe.
    'CHECK_REVOKE_TOKEN': True,  # nosec B105
}

CLERK_ISSUER = env('CLERK_ISSUER').rstrip('/')
CLERK_SECRET_KEY = env('CLERK_SECRET_KEY')
CLERK_AUTHORIZED_PARTIES = env.list('CLERK_AUTHORIZED_PARTIES')

# Vide : moteur simulé, sans valeur médicale. Rempli : service d'inférence réel.
INFERENCE_URL = env('INFERENCE_URL', default='')

# Automatisation (n8n). Vides : aucun événement envoyé et l'API d'automatisation refuse tout.
N8N_WEBHOOK_URL = env('N8N_WEBHOOK_URL', default='')
AUTOMATISATION_SECRET = env('AUTOMATISATION_SECRET', default='')
URL_FRONTEND = env('URL_FRONTEND', default='http://localhost:5173')
# Vrai : à l'envoi d'une photo, n8n pilote le parcours (modèle, affectation, notifications).
# Faux : Django analyse tout de suite, comme sans n8n.
ORCHESTRATION_N8N = env.bool('ORCHESTRATION_N8N', default=False)

# Supervision : jeton que Prometheus présente pour lire /metrics. Vide : /metrics refuse tout.
METRIQUES_JETON = env('METRIQUES_JETON', default='')

# Temps réel (messagerie, notifications). Avec Redis, plusieurs serveurs se partagent les
# connexions ; sans, une couche en mémoire suffit pour un seul processus (tests, dépannage).
ASGI_APPLICATION = 'config.asgi.application'
REDIS_URL = env('REDIS_URL', default='')
CHANNEL_LAYERS = {
    'default': (
        {
            'BACKEND': 'channels_redis.core.RedisChannelLayer',
            'CONFIG': {
                'hosts': [
                    {
                        'address': REDIS_URL,
                        # Redis injoignable : on le sait en 3 s, pas après le délai TCP du système.
                        'socket_connect_timeout': 3,
                        # Connexions inactives gardées vivantes (pare-feu, NAT, Kubernetes)...
                        'socket_keepalive': True,
                        # ...et vérifiées avant usage si elles ont dormi plus de 30 s.
                        'health_check_interval': 30,
                    }
                ]
            },
        }
        if REDIS_URL
        else {'BACKEND': 'channels.layers.InMemoryChannelLayer'}
    )
}
# Fixé sur le test d'efficientnet-b0-v1 : à 0,7, 64 % des images gardées, 91 % justes.
SEUIL_CONFIANCE = env.float('SEUIL_CONFIANCE', default=0.7)

# Argon2id (OWASP), puis PBKDF2 pour les anciens hachages, convertis à la connexion.
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.Argon2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
]

MIDDLEWARE = [
    # Mesure chaque requête (durée, code HTTP) pour Prometheus : en premier, pour tout compter.
    'config.mesure_http.MesureHttp',
    'django.middleware.security.SecurityMiddleware',
    # En production (Daphne, Kubernetes), sert les fichiers statiques de l'administration.
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django.middleware.csp.ContentSecurityPolicyMiddleware',
    'config.entetes.csp_administration',
    'config.entetes.entetes_de_securite',
]

# Sécurité des réponses (constats DAST) : le navigateur ne charge que nos propres ressources,
# et aucun autre site ne peut afficher nos pages dans un cadre.
SECURE_CSP = {
    'default-src': [CSP.SELF],
    'img-src': [CSP.SELF, 'data:'],
    'object-src': [CSP.NONE],
    'base-uri': [CSP.NONE],
    'form-action': [CSP.SELF],
    'frame-ancestors': [CSP.NONE],
}
# En production (HTTPS), le navigateur refuse ensuite tout accès en HTTP pendant un an.
SECURE_HSTS_SECONDS = 0 if DEBUG else 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
# Cookies de l'administration : jamais lus par JavaScript, envoyés en HTTPS seuls en production.
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

DATABASES = {
    'default': {
        **env.db('DATABASE_URL'),
        # Réutilise la connexion entre les requêtes au lieu d'en ouvrir une à chaque fois.
        'CONN_MAX_AGE': 60,
        'CONN_HEALTH_CHECKS': True,
        # Si la base est en panne, on échoue vite au lieu de bloquer la requête.
        'OPTIONS': {'connect_timeout': 3},
    }
}


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'fr'

TIME_ZONE = 'Africa/Tunis'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
# Cible de « collectstatic » pour l'image Docker de production.
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Administration Django (Jazzmin) : réservée à l'équipe technique ; l'administrateur métier
# travaille dans l'espace web. Icônes Font Awesome, livrées avec Jazzmin (pas de CDN).
JAZZMIN_SETTINGS = {
    'site_title': 'SkinLens · Administration',
    'site_header': 'SkinLens',
    'site_brand': 'SkinLens',
    'site_logo': 'skinlens/logo.svg',
    'login_logo': 'skinlens/logo.svg',
    'site_logo_classes': '',
    'welcome_sign': 'Administration technique de SkinLens',
    'copyright': 'SkinLens · ING-5 GLSI TEK-UP',
    'search_model': ['accounts.User', 'analyses.Analyse'],
    'user_avatar': None,
    'topmenu_links': [
        {'name': 'Espace SkinLens', 'url': URL_FRONTEND + '/espace', 'new_window': True},
        {'model': 'accounts.User'},
        {'model': 'analyses.Analyse'},
    ],
    'show_ui_builder': False,
    'changeform_format': 'horizontal_tabs',
    'order_with_respect_to': ['accounts', 'analyses', 'messagerie', 'automatisation', 'audit'],
    'icons': {
        'accounts.User': 'fas fa-user-md',
        'auth.Group': 'fas fa-users',
        'analyses.Analyse': 'fas fa-microscope',
        'analyses.Lesion': 'fas fa-dot-circle',
        'analyses.Consentement': 'fas fa-file-signature',
        'analyses.Validation': 'fas fa-check-double',
        'analyses.ClasseLesion': 'fas fa-tags',
        'analyses.VersionModele': 'fas fa-microchip',
        'analyses.CarteClasse': 'fas fa-image',
        'messagerie.Conversation': 'fas fa-comments',
        'messagerie.Notification': 'fas fa-bell',
        'automatisation.Notification': 'fas fa-paper-plane',
        'audit.Trace': 'fas fa-book',
    },
    'default_icon_parents': 'fas fa-folder',
    'default_icon_children': 'fas fa-circle',
    'custom_css': 'skinlens/admin.css',
    # Pas de police Google : la CSP n'autorise aucune ressource externe (polices du système).
    'use_google_fonts_cdn': False,
}
JAZZMIN_UI_TWEAKS = {
    'navbar': 'navbar-white navbar-light',
    'sidebar': 'sidebar-dark-warning',
    'sidebar_nav_flat_style': True,
    'sidebar_nav_child_indent': True,
    'brand_colour': False,
    'accent': 'accent-warning',
    'button_classes': {'primary': 'btn-primary', 'danger': 'btn-danger'},
}

# Pas de MEDIA_URL : une image médicale ne sort que par une vue qui vérifie le propriétaire.
MEDIA_ROOT = BASE_DIR / 'media'


# Affiche chaque requête SQL dans la console (avec DEBUG) : sert à repérer les requêtes N+1.
if env.bool('DJANGO_LOG_SQL', default=False):
    LOGGING = {
        'version': 1,
        'disable_existing_loggers': False,
        'handlers': {'console': {'class': 'logging.StreamHandler'}},
        'loggers': {'django.db.backends': {'level': 'DEBUG', 'handlers': ['console']}},
    }


# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration

MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}
