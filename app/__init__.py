
import os

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from app.main import main_bp
from app.config import Config, DevelopmentConfig, TestingConfig, ProductionConfig

db = SQLAlchemy()
migrate = Migrate()

config_classes = {
    "dev": DevelopmentConfig,
    "test": TestingConfig,
    "prod": ProductionConfig,
}


def create_app(config_name=None):
    if config_name is None:
        config_name = os.getenv("APP_CONFIG", "dev")

    if config_name not in config_classes:
        raise ValueError(f"Unknown app configuration: {config_name}")

    if config_name == "prod":
        for variable in ("DATABASE_URL", "JWT_SECRET_KEY"):
            if not os.getenv(variable):
                raise RuntimeError(
                    f"{variable} must be set for production"
                )

    app = Flask(__name__)

    config_class = config_classes[config_name]
    from app import models
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)

    from app.auth import auth_bp
    from app.tasks import tasks_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(tasks_bp)

    return app

