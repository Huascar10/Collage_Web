"""Fábrica principal de la aplicación Flask para Nuestra Historia."""
from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFError
from werkzeug.middleware.proxy_fix import ProxyFix

from app.cli import register_cli
from app.config import get_config_class
from app.extensions import csrf, db, login_manager, migrate
from app.models import User
from app.routes import register_blueprints
from app.services import get_ambient_background_photos, get_site_settings
from app.utils.assets import (
    get_asset_availability,
    get_available_music_tracks,
    get_available_sfx,
    get_protagonist_photos,
)
from app.utils.dates import format_date_es, format_datetime_es
from app.utils.opengraph import build_og_metadata


def create_app(env_name: str | None = None, config_overrides: dict | None = None) -> Flask:
    load_dotenv()

    project_root = Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder=str(project_root / "static"),
        static_url_path="/static",
    )

    config_cls = get_config_class(env_name)
    app.config.from_object(config_cls)
    if config_overrides:
        app.config.update(config_overrides)

    # Soporte para reverse proxy (Render HTTPS): activa ProxyFix en producción aunque create_app() reciba env_name=None
    is_production = (
        env_name == "production"
        or (os.getenv("APP_ENV") or "").strip().lower() == "production"
        or (os.getenv("FLASK_ENV") or "").strip().lower() == "production"
        or bool(os.getenv("RENDER"))
        or bool(app.config.get("SESSION_COOKIE_SECURE"))
    )
    if is_production and not app.config.get("TESTING"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)  # type: ignore[assignment]

    # Inicializar extensiones
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Inicia sesión con tu cuenta privada para continuar."
    login_manager.login_message_category = "info"

    @login_manager.user_loader
    def load_user(user_id: str) -> User | None:
        try:
            user = db.session.get(User, int(user_id))
            if user and user.is_active:
                return user
            return None
        except (TypeError, ValueError):
            return None

    # Filtros Jinja
    app.jinja_env.filters["date_es"] = format_date_es
    app.jinja_env.filters["datetime_es"] = format_datetime_es

    # Contexto global para plantillas
    @app.context_processor
    def inject_globals():
        assets = get_asset_availability()
        music_tracks = get_available_music_tracks()
        sfx_effects = get_available_sfx()
        settings = get_site_settings()
        ambient_photos = get_ambient_background_photos(limit=6)
        protagonist_photos = get_protagonist_photos()

        private_endpoints = {"auth.login", "auth.account", "memories.create", "memories.edit"}
        robots = "noindex, nofollow" if (
            request.blueprint == "admin" or request.endpoint in private_endpoints
        ) else ""
        default_og = build_og_metadata(
            site_settings=settings,
            robots=robots,
        )

        return {
            "site_settings": settings,
            "og": default_og,
            "assets_available": assets,
            "music_tracks": music_tracks,
            "sfx_effects": sfx_effects,
            "ambient_photos": ambient_photos,
            "protagonist_photos": protagonist_photos,
            "current_year": datetime.now(timezone.utc).year,
            "max_photo_mb": app.config.get("MAX_PHOTO_SIZE_MB", 10),
            "max_photos_per_memory": app.config.get("MAX_PHOTOS_PER_MEMORY", 10),
        }

    # Cabeceras de seguridad HTTP
    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        return response

    # Manejadores de errores centralizados
    def _wants_json() -> bool:
        return request.path.startswith("/api/") or request.accept_mimetypes.best == "application/json"

    @app.errorhandler(403)
    def handle_403(_err):
        if _wants_json():
            return jsonify({"error": "No tienes permisos para acceder a este recurso."}), 403
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def handle_404(_err):
        if _wants_json():
            return jsonify({"error": "Recurso no encontrado."}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def handle_413(_err):
        msg = "Los archivos enviados superan el tamaño máximo permitido."
        if _wants_json():
            return jsonify({"error": msg}), 413
        return render_template("errors/500.html", error_message=msg), 413

    @app.errorhandler(429)
    def handle_429(_err):
        if _wants_json():
            return jsonify({"error": "Demasiadas solicitudes. Intenta de nuevo en unos minutos."}), 429
        return render_template("errors/429.html"), 429

    @app.errorhandler(CSRFError)
    def handle_csrf_error(err):
        if _wants_json():
            return jsonify({"error": "Token de seguridad CSRF inválido o caducado. Recarga la página."}), 400
        return render_template("errors/403.html", custom_message="La sesión de seguridad expiró. Recarga e intenta de nuevo."), 400

    @app.errorhandler(500)
    def handle_500(_err):
        db.session.rollback()
        if _wants_json():
            return jsonify({"error": "Error interno del servidor."}), 500
        return render_template("errors/500.html"), 500

    register_blueprints(app)
    register_cli(app)

    return app


def __getattr__(name: str):
    """Compatibilidad con `gunicorn app:app` si Render usa el comando de arranque por defecto."""
    if name == "app":
        return create_app()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
