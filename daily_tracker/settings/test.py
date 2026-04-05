from daily_tracker.base import *

DEBUG = True

ALLOWED_HOSTS = ["*"]

# Use SQLite for local testing
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "test_db.sqlite3",
    }
}

CORS_ORIGIN_ALLOW_ALL = True
