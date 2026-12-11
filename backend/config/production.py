"""Production only, behind a TLS-terminating reverse proxy."""
import re
from django.core.exceptions import ImproperlyConfigured
from .settings import *

DEBUG = False
PUBLIC_HOST = os.environ.get("PUBLIC_HOST", "").strip().lower()
if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+", PUBLIC_HOST):
    raise ImproperlyConfigured("PUBLIC_HOST doit être un nom de domaine sans protocole ni port.")
if len(SECRET_KEY)<50 or len(set(SECRET_KEY))<5 or SECRET_KEY.startswith(("local-development","django-insecure-")):
    raise ImproperlyConfigured("Générez une clé Django de production aléatoire (50 caractères minimum).")
if len(DATABASES["default"]["PASSWORD"])<16 or DATABASES["default"]["PASSWORD"]=="local_dev_only_change_me":
    raise ImproperlyConfigured("Mot de passe PostgreSQL de production requis (16 caractères minimum).")
ALLOWED_HOSTS = [PUBLIC_HOST, "backend"]
CSRF_TRUSTED_ORIGINS = ["https://" + PUBLIC_HOST]
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_REFERRER_POLICY = "same-origin"
REST_FRAMEWORK = {**REST_FRAMEWORK,"DEFAULT_RENDERER_CLASSES":["rest_framework.renderers.JSONRenderer"]}
