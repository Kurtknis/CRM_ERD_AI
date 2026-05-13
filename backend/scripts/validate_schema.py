import os
import sys
from pathlib import Path

from sqlalchemy import inspect


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app, db  # noqa: E402
import app.models  # noqa: F401,E402


def validate_schema():
    app = create_app(os.getenv("FLASK_ENV", "development"))
    with app.app_context():
        inspector = inspect(db.engine)
        db_tables = set(inspector.get_table_names())
        model_tables = set(db.metadata.tables.keys())

        missing_tables = sorted(model_tables - db_tables)
        extra_tables = sorted((db_tables - model_tables) - {"alembic_version"})

        missing_columns = {}
        extra_columns = {}
        for table_name, table in db.metadata.tables.items():
            if table_name not in db_tables:
                continue
            db_columns = {column["name"] for column in inspector.get_columns(table_name)}
            model_columns = set(table.columns.keys())
            missing = sorted(model_columns - db_columns)
            extra = sorted(db_columns - model_columns)
            if missing:
                missing_columns[table_name] = missing
            if extra:
                extra_columns[table_name] = extra

        problems = {
            "missing_tables": missing_tables,
            "extra_tables": extra_tables,
            "missing_columns": missing_columns,
            "extra_columns": extra_columns,
        }

        if any(problems.values()):
            print("[FAIL] Schema drift detected:")
            print(problems)
            raise SystemExit(1)

        print("[OK] PostgreSQL schema matches SQLAlchemy metadata")


if __name__ == "__main__":
    validate_schema()
