import os
SECRET_KEY = "x"; USE_TZ = True; INSTALLED_APPS = ["app"]; DEFAULT_AUTO_FIELD = "django.db.models.AutoField"
if os.environ.get("DB") == "postgres":
    DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql", "NAME": "postgres", "USER": "postgres", "PASSWORD": "pw", "HOST": "localhost", "PORT": os.environ.get("PGPORT")}}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": "db.sqlite3"}}
