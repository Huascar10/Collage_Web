"""Decoradores de autorización del lado servidor para Nuestra Historia."""
from functools import wraps
from flask import abort, jsonify, redirect, request, url_for
from flask_login import current_user


def _is_api_request() -> bool:
    return request.path.startswith("/api/") or request.accept_mimetypes.best == "application/json"


def member_required(view):
    """Requiere cuenta activa (miembro o administrador)."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            if _is_api_request():
                return jsonify({"error": "Debes iniciar sesión para realizar esta acción."}), 401
            return redirect(url_for("auth.login", next=request.full_path))
        if not current_user.is_active:
            if _is_api_request():
                return jsonify({"error": "Tu cuenta se encuentra desactivada."}), 403
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    """Requiere cuenta activa con rol de administrador principal."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            if _is_api_request():
                return jsonify({"error": "Autenticación requerida."}), 401
            return redirect(url_for("auth.login", next=request.full_path))
        if not current_user.is_active or not current_user.is_admin:
            if _is_api_request():
                return jsonify({"error": "Acceso restringido al administrador."}), 403
            abort(403)
        return view(*args, **kwargs)

    return wrapped
