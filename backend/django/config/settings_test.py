import os
os.environ.setdefault("DJANGO_SECRET_KEY","test-only-secret-key-not-for-production")
os.environ.setdefault("DEBUG","True")
from .settings import *
DEBUG = True
DATABASES = {"default": {"ENGINE":"django.db.backends.sqlite3","NAME":":memory:"}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
AUTH_PASSWORD_VALIDATORS = []
SECURE_SSL_REDIRECT = False
