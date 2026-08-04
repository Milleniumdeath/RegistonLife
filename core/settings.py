import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# .env faylini yuklaymiz (agar mavjud bo'lsa)
load_dotenv(BASE_DIR / '.env')


def env_bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in ('1', 'true', 'yes', 'on')


def env_list(name, default=''):
    """Vergul bilan ajratilgan ro'yxat: bo'sh qiymatlar tashlab yuboriladi."""
    return [item.strip() for item in os.getenv(name, default).split(',') if item.strip()]


# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv(
    'DJANGO_SECRET_KEY',
    'django-insecure-tt2h1%@8xxrc=*c32u8$vdm#07y=0x#0f=*0$&-)keadzh0!bn',
)

# SECURITY WARNING: don't run with debug turned on in production!
# Sukut bo'yicha False — .env unutilsa ham prod'da debug yoqilib qolmasin.
# Lokal ishlashda .env dagi DJANGO_DEBUG=True buni yoqadi.
DEBUG = env_bool('DJANGO_DEBUG', False)

# Prod'da har doim aniq domenlar ro'yxati beriladi (DJANGO_ALLOWED_HOSTS).
ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS') or (
    ['localhost', '127.0.0.1', '[::1]'] if DEBUG else []
)

# HTTPS ortidagi POST so'rovlar (admin login, forma yuborish) uchun shart.
# Masalan: https://foydalanuvchi.pythonanywhere.com
CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_TRUSTED_ORIGINS')

# PythonAnywhere (va boshqa reverse-proxy'lar) SSL'ni o'zi tugatadi va
# asl protokolni shu sarlavhada uzatadi. Busiz request.is_secure() False
# qaytaradi va secure cookie'lar ishlamaydi.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Google Sign-In (GIS) popup credential'ni opener oynaga qaytara olishi uchun.
# Django 4.1+ sukut bo'yicha COOP='same-origin' qo'yadi — bu popup bilan aloqani
# uzib, Google kirishni buzadi. 'same-origin-allow-popups' xavfsizlikni saqlab,
# o'zimiz ochgan popuplar bilan aloqaga ruxsat beradi.
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin-allow-popups'

# Custom User Model
AUTH_USER_MODEL = 'authentication.User'

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',  # Allauth uchun kerak

    # Third-party packages
    'rest_framework',
    'rest_framework.authtoken',
    'rest_framework_simplejwt',
    'corsheaders',

    # Auth & Google OAuth packages
    'dj_rest_auth',
    'dj_rest_auth.registration',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',

    # Local Apps
    'authentication',
    'pool_config',
    'bookings',
    'shifts',
    'visits',
    'expenses',
    'transactions',
    'reports',
]

SITE_ID = 1

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',  # CORS birinchi turishi lozim
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',  # Allauth middleware
]

# WhiteNoise: prod'da /static/ ni WSGI ilovaning o'zi beradi, shu tufayli
# hosting'dagi statik fayl "mapping" sozlanmagan bo'lsa ham ikonka/logo
# yo'qolmaydi. SecurityMiddleware'dan keyin turishi shart.
#
# Dev'da qo'shilmaydi: u yerda `runserver` fayllarni to'g'ridan-to'g'ri
# `static/` dan beradi — ya'ni o'zgartirilgan rasm darhol ko'rinadi va
# `collectstatic` qilish shart emas.
if not DEBUG:
    MIDDLEWARE.insert(
        MIDDLEWARE.index('django.middleware.security.SecurityMiddleware') + 1,
        'whitenoise.middleware.WhiteNoiseMiddleware',
    )

ROOT_URLCONF = 'core.urls'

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
                'django.template.context_processors.static',  # <--- Rasm va CSS'lar HTML'da bexato chiqishi uchun
                'django.template.context_processors.media',   # <--- Media fayllar uchun
                'core.context_processors.google_client_id',   # <--- Google OAuth Client ID
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',  # Hozircha SQLite, keyinchalik PostgreSQL ga o'tkazish oson
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# REST Framework Config (JWT + Permissions)
REST_FRAMEWORK = {
    # FAQAT JWT. SessionAuthentication ataylab qo'shilmagan: u Django sessiyasi
    # (masalan /admin/ ga kirgan xodim) bo'lganda Bearer'siz so'rovlarga CSRF
    # talab qilib, Google kirishni "403 CSRF Failed" bilan sindiradi.
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
}

# Simple JWT Settings
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=1),  # Dynamic ishlash uchun 1 kun
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

# dj-rest-auth configuration
REST_AUTH = {
    'USE_JWT': True,
    'JWT_AUTH_HTTPONLY': False,
}

# CORS Settings
# Frontend shu Django'ning o'zidan (template'lardan) beriladi, ya'ni so'rovlar
# bir xil origin'dan keladi va prod'da CORS umuman kerak emas. Boshqa domendagi
# mijoz kerak bo'lsa — DJANGO_CORS_ALLOWED_ORIGINS ga qo'shiladi.
CORS_ALLOW_ALL_ORIGINS = DEBUG
CORS_ALLOWED_ORIGINS = env_list('DJANGO_CORS_ALLOWED_ORIGINS')
CORS_ALLOW_CREDENTIALS = True

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization
LANGUAGE_CODE = 'uz-uz'
TIME_ZONE = 'Asia/Tashkent'
USE_I18N = True
USE_TZ = True

# Static & Media files
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']   # logo, PWA ikonkalari shu yerda
STATIC_ROOT = BASE_DIR / 'staticfiles'     # `collectstatic` shu yerga yig'adi

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'            # foydalanuvchi yuklagan to'lov cheklari

# Prod'da /media/ ni Django'ning o'zi bersinmi? (core/urls.py ga qarang)
# Hosting'da statik fayl mapping'i sozlangan bo'lsa — False qoldiring.
SERVE_MEDIA_FILES = env_bool('DJANGO_SERVE_MEDIA', False)

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        # Manifest'siz variant: fayl nomlariga hash qo'shilmaydi, shuning uchun
        # sw.js/manifest.json keshi va {% static %} havolalari deploy'dan keyin
        # ham buzilmaydi. Gzip/Brotli siqilgan nusxalar esa yaratiladi.
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Google OAuth2 — ID Token'ni tekshirishda audience (client_id) sifatida ishlatiladi
GOOGLE_OAUTH_CLIENT_ID = os.getenv('GOOGLE_OAUTH_CLIENT_ID', '')

# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '')
TELEGRAM_ADMIN_CHAT_ID = os.getenv('TELEGRAM_ADMIN_CHAT_ID', '')

# --- Ishlab chiqarish (production) xavfsizligi ---
# Faqat DEBUG=False bo'lganda yoqiladi, lokal ishlashga xalaqit qilmaydi.
if not DEBUG:
    # Cookie'lar faqat HTTPS orqali yuborilsin.
    # HTTPS hali sozlanmagan bo'lsa: DJANGO_SECURE_COOKIES=False
    _secure_cookies = env_bool('DJANGO_SECURE_COOKIES', True)
    SESSION_COOKIE_SECURE = _secure_cookies
    CSRF_COOKIE_SECURE = _secure_cookies

    # Eslatma: Google redirect oqimidagi `g_csrf_token` cookie'sini Google'ning
    # o'z kutubxonasi qo'yadi (SameSite=None), Django sessiyasi u yerda
    # ishlatilmaydi — shuning uchun SESSION_COOKIE_SAMESITE 'Lax' qolaveradi.

    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'

    # HTTPS'ga yo'naltirishni odatda hosting o'zi bajaradi
    # (PythonAnywhere: Web tab → "Force HTTPS"), shuning uchun sukut bo'yicha
    # o'chirilgan — ikki tomonlama yo'naltirish tsiklining oldini oladi.
    SECURE_SSL_REDIRECT = env_bool('DJANGO_SECURE_SSL_REDIRECT', False)

    # HSTS — brauzer domenni HTTPS'ga "yopishtiradi". Domen to'liq HTTPS'da
    # ishlayotganiga ishonch hosil qilgandan keyin yoqing (masalan 31536000).
    SECURE_HSTS_SECONDS = int(os.getenv('DJANGO_HSTS_SECONDS', '0'))
    if SECURE_HSTS_SECONDS:
        SECURE_HSTS_INCLUDE_SUBDOMAINS = True
        SECURE_HSTS_PRELOAD = True

# --- Logging ---
# DEBUG=False bo'lganda Django xatoliklarni sukut bo'yicha faqat mail_admins'ga
# yuboradi; pochta sozlanmagani uchun traceback yo'qoladi. Konsolga (stderr)
# yozamiz — PythonAnywhere buni Web tab → "Error log" da ko'rsatadi.
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {'format': '[{asctime}] {levelname} {name}: {message}', 'style': '{'},
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'verbose'},
    },
    'root': {'handlers': ['console'], 'level': 'INFO'},
    'loggers': {
        'django.request': {'handlers': ['console'], 'level': 'ERROR', 'propagate': False},
    },
}