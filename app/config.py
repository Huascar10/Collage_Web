"""Configuración por entorno para Nuestra Historia (desarrollo, pruebas y producción)."""
import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INSTANCE_DIR = BASE_DIR / "instance"


def _normalize_database_url(raw_url: str | None, default_sqlite: Path) -> str:
    """Normaliza DATABASE_URL (compatibilidad Neon/Render postgres:// -> postgresql://)."""
    if not raw_url or not raw_url.strip():
        default_sqlite.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite:///{default_sqlite.as_posix()}"
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    return url


def _bool_env(name: str, default: bool = False) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


class BaseConfig:
    APP_NAME = "Nuestra Historia"
    APP_SUBTITLE = "Tres personas, cientos de recuerdos y una historia que sigue creciendo."
    APP_TAGLINE = "Un lugar para guardar todo lo que no queremos olvidar."

    SECRET_KEY = os.getenv("SECRET_KEY") or "dev-only-nuestra-historia-secret-key-change-me"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    # Sesiones y cookies seguras
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _bool_env("SESSION_COOKIE_SECURE", default=False)
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = _bool_env("SESSION_COOKIE_SECURE", default=False)
    PERMANENT_SESSION_LIFETIME = timedelta(days=14)

    # CSRF
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 60 * 60 * 6  # 6 horas

    # Límites de carga y fotografías
    MAX_PHOTO_SIZE_MB = int(os.getenv("MAX_PHOTO_SIZE_MB", "10"))
    MAX_PHOTOS_PER_MEMORY = int(os.getenv("MAX_PHOTOS_PER_MEMORY", "10"))
    MAX_CONTENT_LENGTH = (MAX_PHOTO_SIZE_MB * MAX_PHOTOS_PER_MEMORY + 5) * 1024 * 1024
    ALLOWED_PHOTO_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif"}
    ALLOWED_PHOTO_MIMES = {
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/gif",
    }
    MAX_PHOTO_DIMENSION = 10000
    MIN_PHOTO_DIMENSION = 16

    # Almacenamiento abstracto
    STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local").strip().lower()
    LOCAL_UPLOAD_DIR = str(
        (BASE_DIR / os.getenv("LOCAL_UPLOAD_DIR", "instance/uploads")).resolve()
        if not Path(os.getenv("LOCAL_UPLOAD_DIR", "instance/uploads")).is_absolute()
        else Path(os.getenv("LOCAL_UPLOAD_DIR", "instance/uploads"))
    )
    S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME", "")
    S3_REGION = os.getenv("S3_REGION", "auto")
    S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL", "")
    S3_ACCESS_KEY_ID = os.getenv("S3_ACCESS_KEY_ID", "")
    S3_SECRET_ACCESS_KEY = os.getenv("S3_SECRET_ACCESS_KEY", "")
    S3_PUBLIC_BASE_URL = os.getenv("S3_PUBLIC_BASE_URL", "")

    # Seguridad de inicio de sesión
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_LOCKOUT_MINUTES = 15
    MAX_PRIVATE_ACCOUNTS = 3

    # URL pública canónica (para Open Graph / WhatsApp / QR en producción;
    # en Render toma RENDER_EXTERNAL_URL automáticamente si PUBLIC_BASE_URL está vacío)
    PUBLIC_BASE_URL = (
        os.getenv("PUBLIC_BASE_URL") or os.getenv("RENDER_EXTERNAL_URL") or ""
    ).strip().rstrip("/")

    # Paginación
    MEMORIES_PER_PAGE = 9
    GALLERY_PER_PAGE = 24


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = _normalize_database_url(
        os.getenv("DATABASE_URL"), INSTANCE_DIR / "nuestra_historia.db"
    )


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    WTF_CSRF_ENABLED = True
    SECRET_KEY = "test-secret-key-nuestra-historia"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SECURE = False
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_LOCKOUT_MINUTES = 15


class ProductionConfig(BaseConfig):
    DEBUG = False
    SESSION_COOKIE_SECURE = _bool_env("SESSION_COOKIE_SECURE", default=True)
    REMEMBER_COOKIE_SECURE = _bool_env("SESSION_COOKIE_SECURE", default=True)
    SQLALCHEMY_DATABASE_URI = _normalize_database_url(
        os.getenv("DATABASE_URL"), INSTANCE_DIR / "nuestra_historia.db"
    )
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config_class(env_name: str | None = None):
    name = (env_name or os.getenv("APP_ENV") or os.getenv("FLASK_ENV") or "development").strip().lower()
    return CONFIG_MAP.get(name, DevelopmentConfig)
