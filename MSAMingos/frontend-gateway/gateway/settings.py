"""
Django settings for frontend-gateway.
"""

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-frontend-gateway-secret-key-change-in-production'

DEBUG = True

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.contenttypes',
    'django.contrib.staticfiles',
    'django.contrib.messages',
    'django.contrib.sessions',
    'portal',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'gateway.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'gateway.wsgi.application'

# No database — this service only proxies to microservices
DATABASES = {}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

STATIC_URL = '/static/'

# Session backend that doesn't require a database
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
    }
}

# Microservice URLs
# Override via environment variables (e.g. Docker service names).
SERVICE_URLS = {
    'menu': os.environ.get('MENU_SERVICE_URL', 'http://127.0.0.1:8010'),
    'inventory': os.environ.get('INVENTORY_SERVICE_URL', 'http://127.0.0.1:8011'),
    'recipe': os.environ.get('RECIPE_SERVICE_URL', 'http://127.0.0.1:8012'),
    'orders': os.environ.get('ORDERS_SERVICE_URL', 'http://127.0.0.1:8013'),
    'analytics': os.environ.get('ANALYTICS_SERVICE_URL', 'http://127.0.0.1:8014'),
}
