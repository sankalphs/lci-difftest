import sys

from django.conf import settings
from django.core.management import execute_from_command_line

import os
settings.configure(INSTALLED_APPS=["app"], DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": os.environ.get("DJ_DB", ":memory:")}}, DEFAULT_AUTO_FIELD="django.db.models.AutoField", USE_TZ=True)
execute_from_command_line(sys.argv)
