"""Registro de Blueprints de Nuestra Historia."""
from app.routes.admin import admin_bp
from app.routes.api import api_bp
from app.routes.auth import auth_bp
from app.routes.memories import memories_bp
from app.routes.public import public_bp


def register_blueprints(app) -> None:
    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(memories_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)
