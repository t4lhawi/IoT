from pathlib import Path
import os

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

<<<<<<< HEAD
# --- Secrets: read from environment variables (set them in the PythonAnywhere
# WSGI file, above the get_wsgi_application() import). Never hardcode them. ---
# Example in the WSGI file:
#   os.environ['SECRET_KEY'] = 'dmRD3VK3mTYi9pdAfL7grtVyTmZ9NVP4koyLucuxwHU='
#   os.environ['TELEGRAM_BOT_TOKEN'] = '9202132655:AAExOIG8AFAwd6yIk62T08OUBWcMvyTEHVI'
#   os.environ['TELEGRAM_CHAT_ID'] = '1783986188'
SECRET_KEY = os.environ.get('SECRET_KEY', 'dmRD3VK3mTYi9pdAfL7grtVyTmZ9NVP4koyLucuxwHU=')
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '9202132655:AAE9Q97EzlKxJoPfrE7Y7p8Ze1muzA6O3Bs')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID', '1783986188')
=======
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-x_4+&26)^y#0i^ija8u_ewsb&y9n3y304&q4=1jb#v$hhif%cj'
>>>>>>> 917e28abe75bdb3f52d0c1061637584c7a7883ff

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = False

ALLOWED_HOSTS = ['*']


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'sensor_data',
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

ROOT_URLCONF = 'iot_dashboard.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        # Lets Django find the built frontend's index.html if a view renders it
        'DIRS': [BASE_DIR / 'frontend' / 'dist'],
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

WSGI_APPLICATION = 'iot_dashboard.wsgi.application'


# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Casablanca'
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
# collectstatic copies everything here; map /static/ to this folder on the PythonAnywhere Web tab
STATIC_ROOT = BASE_DIR / 'staticfiles'
# Source folders (must differ from STATIC_ROOT). This is where the Vite build lives.
STATICFILES_DIRS = [BASE_DIR / 'frontend' / 'dist']


# Email (prints emails to the console/log)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

DEFAULT_AUTO_FIELD = 'django.db.models.AutoField'