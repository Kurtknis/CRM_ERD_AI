"""Reset the development PostgreSQL schema before clean Flask-Migrate rebuild.

Usage:
    python scripts/reset_postgres_schema.py --yes

This is intended for local development/demo databases only. It drops every
object in the configured PostgreSQL schema. It intentionally does not create
tables or write alembic_version; Flask-Migrate owns those steps.
"""

import argparse
import os
import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app, db  # noqa: E402


def ensure_database_exists(engine):
    database_name = engine.url.database
    try:
        with engine.connect():
            return
    except OperationalError as exc:
        if "does not exist" not in str(exc).lower():
            raise

    admin_url = engine.url.set(database="postgres")
    admin_engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    quoted_name = database_name.replace('"', '""')
    with admin_engine.connect() as connection:
        exists = connection.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": database_name},
        ).scalar()
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{quoted_name}"'))
            print(f"[OK] PostgreSQL database created: {database_name}")
    admin_engine.dispose()
    engine.dispose()


def reset_schema():
    app = create_app(os.getenv("FLASK_ENV", "development"))
    with app.app_context():
        engine = db.engine
        if engine.url.get_backend_name() != "postgresql":
            raise RuntimeError(f"This reset script is PostgreSQL-only. Current DB: {engine.url}")

        ensure_database_exists(engine)
        schema = engine.url.query.get("options_schema") or "public"

        with engine.begin() as connection:
            connection.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
            connection.execute(text(f'GRANT ALL ON SCHEMA "{schema}" TO public'))

        print("[OK] PostgreSQL schema reset")
        print("[OK] Ready for: flask db init && flask db migrate && flask db upgrade")


def main():
    parser = argparse.ArgumentParser(description="Reset BurgerPOS PostgreSQL schema.")
    parser.add_argument("--yes", action="store_true", help="Confirm destructive schema reset.")
    args = parser.parse_args()

    if not args.yes:
        raise SystemExit("Refusing to reset database without --yes")

    reset_schema()


if __name__ == "__main__":
    main()
