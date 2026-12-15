import os
import sys
from secrets import token_urlsafe

from django.core.management import execute_from_command_line

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "api.settings")
    if sys.argv[1:2] == ["test"]:
        os.environ["DJANGO_SECRET_KEY"] = token_urlsafe(64)
    execute_from_command_line(sys.argv)
