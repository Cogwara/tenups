"""WSGI config for TENUPS (compatible with Gunicorn and Vercel Python runtime)."""
import logging
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()

# Auto-initialize empty cloud Postgres database on first Vercel cold start
if os.getenv("VERCEL") == "1" and os.getenv("DATABASE_URL"):
    try:
        from django.core.management import call_command
        from django.db import connection

        existing_tables = set(connection.introspection.table_names())
        if "content_category" not in existing_tables:
            call_command("migrate", "--noinput")
            call_command("bootstrap_tenups")
    except Exception as exc:
        logging.getLogger(__name__).warning("Vercel DB auto-bootstrap skipped: %s", exc)

app = application
