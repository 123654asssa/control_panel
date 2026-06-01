from pathlib import Path
from decouple import AutoConfig, Csv
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
config = AutoConfig(search_path=BASE_DIR)

# Ensure writable runtime folders exist before LOGGING is configured.
(PROJECT_ROOT / 'logs').mkdir(parents=True, exist_ok=True)
(BASE_DIR / 'media').mkdir(parents=True, exist_ok=True)
(PROJECT_ROOT / 'backups').mkdir(parents=True, exist_ok=True)
(PROJECT_ROOT / 'staticfiles').mkdir(parents=True, exist_ok=True)

SECRET_KEY = config('DJANGO_SECRET_KEY', default=config('SECRET_KEY', default='unsafe-dev-key-change-me'))
DEBUG = config('DJANGO_DEBUG', default=config('DEBUG', default=True, cast=bool), cast=bool)

_UNSAFE_KEYS = {'unsafe-dev-key-change-me', 'change-this-secret-key', 'dev-only-change-me', 'CHANGE_ME_USE_A_STRONG_RANDOM_SECRET_KEY', 'CHANGE_ME_USE_A_STRONG_RANDOM_SECRET_KEY_64_CHARS'}
if not DEBUG and SECRET_KEY in _UNSAFE_KEYS:
    raise ImproperlyConfigured(
        'Production uchun DJANGO_SECRET_KEY ni kuchli random qiymatga almashtiring.\n'
        'Hosil qilish: python3 -c "import secrets; print(secrets.token_urlsafe(64))"'
    )
if len(SECRET_KEY) < 40 and not DEBUG:
    raise ImproperlyConfigured('DJANGO_SECRET_KEY juda qisqa — kamida 40 ta belgidan iborat bo\'lishi kerak.')

ALLOWED_HOSTS = config('DJANGO_ALLOWED_HOSTS', default=config('ALLOWED_HOSTS', default='127.0.0.1,localhost'), cast=Csv())
CSRF_TRUSTED_ORIGINS = config('DJANGO_CSRF_TRUSTED_ORIGINS', default='', cast=Csv())

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'apps.common',
    'apps.accounts',
    'apps.employees',
    'apps.audit',
    'apps.settings_panel',
    'apps.notifications',
    'apps.backups',
    'apps.catalog',
    'apps.warehouses',
    'apps.stock',
    'apps.documents',
    'apps.partners',
    'apps.finance',
    'apps.debts',
    'apps.sales',
    'apps.approvals',
    'apps.corrections',
    'apps.reports',
    'apps.security',
    'apps.monitoring',
    'apps.data_quality',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'apps.monitoring.middleware.ErrorCaptureMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'apps.accounts.middleware.PermissionRequiredByPathMiddleware',
    'apps.security.middleware.SessionSecurityMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'apps.audit.middleware.AuditRequestMiddleware',
]

ROOT_URLCONF = 'config.urls'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'templates'],
    'APP_DIRS': True,
    'OPTIONS': {
        'context_processors': [
            'django.template.context_processors.debug',
            'django.template.context_processors.request',
            'django.contrib.auth.context_processors.auth',
            'django.contrib.messages.context_processors.messages',
            'apps.settings_panel.context_processors.control_panel_settings',
            'apps.accounts.context_processors.permission_context',
        ]
    },
}]
WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

DB_ENGINE = config('DB_ENGINE', default='sqlite').lower()
if DB_ENGINE in {'postgres', 'postgresql', 'psql'}:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': config('POSTGRES_DB', default=config('DB_NAME', default='control_panel_db')),
            'USER': config('POSTGRES_USER', default=config('DB_USER', default='control_panel_user')),
            'PASSWORD': config('POSTGRES_PASSWORD', default=config('DB_PASSWORD', default='')),
            'HOST': config('POSTGRES_HOST', default=config('DB_HOST', default='127.0.0.1')),
            'PORT': config('POSTGRES_PORT', default=config('DB_PORT', default='5432')),
            'CONN_MAX_AGE': 60,
            'OPTIONS': {'connect_timeout': 10},
        }
    }
else:
    if not DEBUG:
        raise ImproperlyConfigured(
            'Production muhitida SQLite ishlatib bo\'lmaydi. DB_ENGINE=postgres deb o\'rnating.'
        )
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': config('SQLITE_NAME', default=str(BASE_DIR / 'db.sqlite3')),
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 10}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = config('DJANGO_LANGUAGE_CODE', default='uz')
LANGUAGES = [('uz', "O'zbekcha"), ('ru', 'Русский')]
LOCALE_PATHS = [BASE_DIR / 'locale']
TIME_ZONE = config('DJANGO_TIME_ZONE', default=config('TIME_ZONE', default='Asia/Tashkent'))
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = PROJECT_ROOT / 'staticfiles'
STATICFILES_DIRS = [BASE_DIR / 'static'] if (BASE_DIR / 'static').exists() else []
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'login'

# ── Cookie & session security ────────────────────────────────
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_HTTPONLY = False  # Must be False so JS can read it for AJAX (only csrf token, not session)
CSRF_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = config('SESSION_COOKIE_AGE', default=7200, cast=int)
SESSION_EXPIRE_AT_BROWSER_CLOSE = config('SESSION_EXPIRE_AT_BROWSER_CLOSE', default=True, cast=bool)

# ── Upload limits ────────────────────────────────────────────
FILE_UPLOAD_MAX_MEMORY_SIZE = config('FILE_UPLOAD_MAX_MEMORY_SIZE', default=5 * 1024 * 1024, cast=int)
DATA_UPLOAD_MAX_MEMORY_SIZE = config('DATA_UPLOAD_MAX_MEMORY_SIZE', default=10 * 1024 * 1024, cast=int)
MAX_ATTACHMENT_UPLOAD_SIZE = config('MAX_ATTACHMENT_UPLOAD_SIZE', default=15 * 1024 * 1024, cast=int)

# ── Security headers (always on) ─────────────────────────────
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True

# ── Production-only hardening ─────────────────────────────────
if not DEBUG:
    if not ALLOWED_HOSTS or set(ALLOWED_HOSTS) & {'*', ''}:
        raise ImproperlyConfigured('Production uchun DJANGO_ALLOWED_HOSTS aniq domain/IP bilan sozlanishi shart.')

    SESSION_COOKIE_SECURE = config('SESSION_COOKIE_SECURE', default=True, cast=bool)
    CSRF_COOKIE_SECURE = config('CSRF_COOKIE_SECURE', default=True, cast=bool)
    SECURE_SSL_REDIRECT = config('SECURE_SSL_REDIRECT', default=True, cast=bool)
    SECURE_HSTS_SECONDS = config('SECURE_HSTS_SECONDS', default=31536000, cast=int)
    SECURE_HSTS_INCLUDE_SUBDOMAINS = config('SECURE_HSTS_INCLUDE_SUBDOMAINS', default=True, cast=bool)
    SECURE_HSTS_PRELOAD = config('SECURE_HSTS_PRELOAD', default=False, cast=bool)
    _ssl_header = config('SECURE_PROXY_SSL_HEADER', default=True, cast=bool)
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https') if _ssl_header else None
    USE_X_FORWARDED_HOST = True

# ── Business configuration ────────────────────────────────────
HIGH_VALUE_USD_LIMIT = config('HIGH_VALUE_USD_LIMIT', default=25000, cast=int)
HIGH_VALUE_UZS_LIMIT = config('HIGH_VALUE_UZS_LIMIT', default=250000000, cast=int)

# ── Redis / Celery (optional — only used if Redis is available) ─
REDIS_URL = config('REDIS_URL', default='redis://127.0.0.1:6379/3')
CELERY_BROKER_URL = config('CELERY_BROKER_URL', default=REDIS_URL)
CELERY_RESULT_BACKEND = config('CELERY_RESULT_BACKEND', default=REDIS_URL)

# ── Backup ───────────────────────────────────────────────────
BACKUP_DIR = Path(config('BACKUP_DIR', default=str(PROJECT_ROOT / 'backups')))
BACKUP_DAILY_RETENTION_DAYS = config('BACKUP_DAILY_RETENTION_DAYS', default=config('BACKUP_RETENTION_DAILY', default=30, cast=int), cast=int)
BACKUP_MANUAL_FULL_KEEP = config('BACKUP_MANUAL_FULL_KEEP', default=config('BACKUP_RETENTION_FULL', default=10, cast=int), cast=int)
BACKUP_EXCLUDE_SECRETS = config('BACKUP_EXCLUDE_SECRETS', default=True, cast=bool)

# ── Telegram ─────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN = config('TELEGRAM_BOT_TOKEN', default='')
TELEGRAM_ADMIN_IDS = config('TELEGRAM_ADMIN_IDS', default='', cast=Csv())
WEB_PANEL_URL = config('WEB_PANEL_URL', default='')

# ── Security module settings ──────────────────────────────────
SECURITY_LOGIN_MAX_FAILED_ATTEMPTS = config('SECURITY_LOGIN_MAX_FAILED_ATTEMPTS', default=5, cast=int)
SECURITY_LOGIN_LOCK_MINUTES = config('SECURITY_LOGIN_LOCK_MINUTES', default=15, cast=int)
SECURITY_IDLE_TIMEOUT_MINUTES = config('SECURITY_IDLE_TIMEOUT_MINUTES', default=120, cast=int)
SECURITY_SUPERADMIN_2FA_REQUIRED = config('SECURITY_SUPERADMIN_2FA_REQUIRED', default=False, cast=bool)
SECURITY_2FA_CODE_TTL_MINUTES = config('SECURITY_2FA_CODE_TTL_MINUTES', default=5, cast=int)

# ── Monitoring ───────────────────────────────────────────────
MONITORING_CAPTURE_5XX_RESPONSES = config('MONITORING_CAPTURE_5XX_RESPONSES', default=True, cast=bool)
MONITORING_DISK_WARN_PERCENT = config('MONITORING_DISK_WARN_PERCENT', default=85, cast=int)
MONITORING_DISK_CRITICAL_PERCENT = config('MONITORING_DISK_CRITICAL_PERCENT', default=95, cast=int)
MONITORING_SYSTEMD_SERVICES = [
    'control-panel-web',
    'control-panel-bot',
    'control-panel-backup-daily.timer',
    'control-panel-healthcheck.timer',
]

# ── Data Quality ─────────────────────────────────────────────
DATA_QUALITY_DUPLICATE_THRESHOLD = config('DATA_QUALITY_DUPLICATE_THRESHOLD', default=0.82, cast=float)
DATA_QUALITY_ENABLE_PRICE_WARNINGS = config('DATA_QUALITY_ENABLE_PRICE_WARNINGS', default=True, cast=bool)
DATA_QUALITY_ENABLE_PARTNER_PHONE_DEDUPE = config('DATA_QUALITY_ENABLE_PARTNER_PHONE_DEDUPE', default=True, cast=bool)

# ── Logging ──────────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {'format': '[{asctime}] {levelname} {name}: {message}', 'style': '{'},
        'simple': {'format': '{levelname} {name}: {message}', 'style': '{'},
    },
    'handlers': {
        'console': {'class': 'logging.StreamHandler', 'formatter': 'verbose'},
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': str(PROJECT_ROOT / 'logs' / 'django.log'),
            'maxBytes': 10 * 1024 * 1024,
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },
    'root': {'handlers': ['console', 'file'], 'level': 'INFO'},
    'loggers': {
        'django': {'handlers': ['console', 'file'], 'level': 'WARNING', 'propagate': False},
        'django.security': {'handlers': ['console', 'file'], 'level': 'WARNING', 'propagate': False},
        'apps': {'handlers': ['console', 'file'], 'level': 'INFO', 'propagate': False},
    },
}
