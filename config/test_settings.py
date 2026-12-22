import os

os.environ.setdefault("SECRET_KEY", "local-test-key-for-django-rest-framework-only-123456")

from .settings import *  # noqa: F403, E402

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": os.getenv("TEST_DATABASE_PATH", ":memory:")}}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
