"""
Django settings for the FuelConnect project.

FuelConnect is a QR-powered digital marketplace that connects petrol pump
customers with useful digital products, tools, calculators, guides and
learning resources. Every participating petrol pump receives a unique QR code;
customers scan it, open that pump's FuelConnect marketplace page, explore
digital products and purchase them online.

This settings file is written to run both locally (./manage.py runserver) and
inside the ZCode Sites cloud runtime (port 3000, SQLite under $DATA_DIR).
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    'FUELCONNECT_SECRET_KEY',
    'django-insecure-%r_b@p96o9j8r62lw^@b8!ycn^%hk7d!x7)jcnf+gk35lnmahc',
)

DEBUG = os.environ.get('FUELCONNECT_DEBUG', '1') == '1'

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # third-party
    'rest_framework',
    'corsheaders',

    # FuelConnect apps (order matters for FK resolution, not for Django itself)
    'accounts',
    'customers',
    'partners',
    'qr_tracking',
    'catalog',
    'product_assets',
    'cart',
    'orders',
    'payments',
    'digital_delivery',
    'commissions',
    'settlements',
    'subscriptions',
    'creators',
    'coupons',
    'reviews',
    'notifications',
    'analytics',
    'support',
    'audit',
    # Phase-2 / tools
    'tools',
    'admin_panel',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'fuelconnect.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'fuelconnect.context_extras.platform_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'fuelconnect.wsgi.application'

# Database --------------------------------------------------------------------
# Use SQLite. In the ZCode Sites cloud runtime the writable directory is
# $DATA_DIR (/data); locally we fall back to a file next to manage.py.
DATA_DIR = os.environ.get('DATA_DIR')
if DATA_DIR:
    _DB_NAME = str(Path(DATA_DIR) / 'fuelconnect.sqlite3')
else:
    _DB_NAME = str(BASE_DIR / 'db.sqlite3')

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': _DB_NAME,
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = str(Path(DATA_DIR) / 'static') if DATA_DIR else str(BASE_DIR / 'staticfiles')

MEDIA_URL = 'media/'
MEDIA_ROOT = str(Path(DATA_DIR) / 'media') if DATA_DIR else str(BASE_DIR / 'media')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

AUTH_USER_MODEL = 'accounts.User'

# REST Framework --------------------------------------------------------------
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework.authentication.SessionAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.AllowAny',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 24,
    'DEFAULT_THROTTLE_CLASSES': (
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ),
    'DEFAULT_THROTTLE_RATES': {
        'anon': '60/min',
        'user': '300/min',
    },
}

# CORS (open for the demo; tighten in production) -----------------------------
CORS_ALLOW_ALL_ORIGINS = True

# FuelConnect business configuration ------------------------------------------
# Default revenue split between FuelConnect and the petrol pump partner.
# Illustrative 80:20 split, before applicable taxes, gateway costs, refunds
# and other agreed adjustments.
FUELCONNECT_DEFAULT_COMMISSION_RATE = 0.20  # partner gets 20%
# Attribution window: how long a QR referral stays eligible (days).
FUELCONNECT_ATTRIBUTION_WINDOW_DAYS = 7
# Minimum payout threshold for partner settlements (INR).
FUELCONNECT_MIN_PAYOUT = 500
# Signed download link expiry (minutes).
FUELCONNECT_DOWNLOAD_LINK_EXPIRY_MIN = 60

LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'
