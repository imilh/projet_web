import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


# Les réglages sensibles sont lus dans des VARIABLES D'ENVIRONNEMENT : sur
# Alwaysdata on les saisit dans la configuration du site (voir
# DEPLOIEMENT.md). Ainsi, le même settings.py sert sur nos machines et sur
# le serveur, et la clé secrète de production n'est jamais dans le code.

# Clé utilisée pour signer les cookies de session et les jetons CSRF.
# Celle par défaut est publique (elle est dans le code) : seulement en local !
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-9((r=!x6j_+&0f30e#r*@fhtqgj3i6rq-q3$x%h501__3-xltx')

# Mode debug : pages d'erreur détaillées. À désactiver en production
# (DJANGO_DEBUG=False) : sinon les visiteurs verraient le code et les réglages.
DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'

# Noms de domaine autorisés, séparés par des virgules.
# Exemple sur Alwaysdata : DJANGO_ALLOWED_HOSTS=sachapinier.alwaysdata.net
ALLOWED_HOSTS = [host.strip() for host in
                 os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
                 if host.strip()]

# Le site est servi en HTTPS : Django doit accepter les formulaires qui
# viennent de ces adresses https://...
CSRF_TRUSTED_ORIGINS = [f'https://{host}' for host in ALLOWED_HOSTS]

if not DEBUG:
    # En production, les cookies de session et CSRF ne voyagent qu'en HTTPS
    # (personne sur le réseau ne peut les lire).
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'accounts',     # comptes, profils, paramètres
    'orchestras',   # orchestres, adhésions, favoris, tableau de bord
    'chat',         # salons de discussion
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'echo.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        # Dossier des templates communs à tout le site (base.html, home.html).
        'DIRS': [BASE_DIR / 'templates'],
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

WSGI_APPLICATION = 'echo.wsgi.application'


DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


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


# Site en français, heures affichées à l'heure de Paris (utile pour le chat)
LANGUAGE_CODE = 'fr-fr'

TIME_ZONE = 'Europe/Paris'

USE_I18N = True

USE_TZ = True


STATIC_URL = 'static/'

# Dossier de nos fichiers statiques (Bootstrap, jQuery, style.css, nos .js)
STATICFILES_DIRS = [BASE_DIR / 'static']

# Dossier où "python manage.py collectstatic" rassemblera tous les fichiers
# statiques lors du déploiement sur Alwaysdata
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Fichiers envoyés par les utilisateurs (photos de profil)
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Modèle utilisateur personnalisé (accounts/models.py) à la place de celui
# de Django. Doit être défini AVANT la toute première migration.
AUTH_USER_MODEL = 'accounts.User'

# Page où @login_required envoie les visiteurs non connectés
LOGIN_URL = 'accounts:login'


DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
