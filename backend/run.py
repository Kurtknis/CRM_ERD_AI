import os

from app import create_app, db
from app.models import User


app = create_app(os.getenv("FLASK_ENV", "development"))


def verify_database():
    """Check database readiness without mutating schema.

    Schema creation is owned by Flask-Migrate only. Seed data is owned by
    seeders/seed.py only.
    """
    with app.app_context():
        try:
            user_count = User.query.count()
            app.logger.info("Database ready. Current user count: %s", user_count)
        except Exception as exc:
            db.session.rollback()
            app.logger.warning("Database is not migrated yet: %s", exc)


if __name__ == "__main__":
    debug = app.config.get("DEBUG", False)
    is_reloader_child = os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    if not debug or is_reloader_child:
        verify_database()

    app.logger.info("=" * 60)
    app.logger.info("BurgerPOS Backend Server Starting")
    app.logger.info("=" * 60)
    app.logger.info("Server: http://localhost:5000")
    app.logger.info("API Base: http://localhost:5000/api")
    app.logger.info("Health Check: http://localhost:5000/api/health")
    app.logger.info("WebSocket: ws://localhost:5000")
    app.logger.info("=" * 60)

    app.run(host="0.0.0.0", port=5000, debug=debug, use_reloader=False)
