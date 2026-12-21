
import os


class Config:
    pass


class DevelopmentConfig(Config):
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///dev.db"
    )

    # Development-only fallback. Unsafe for production.
    # Production must use a securely configured JWT secret.
    JWT_SECRET_KEY = os.getenv(
        "JWT_SECRET_KEY", "development-only-secret-key"
    )

    JWT_ACCESS_TOKEN_LIFETIME = 3600


class TestingConfig(Config):
    SQLALCHEMY_DATABASE_URI = "sqlite:///test.db"


class ProductionConfig(Config):
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_LIFETIME = 3600

