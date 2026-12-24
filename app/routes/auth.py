"""Rutas de autenticación privada (3 cuentas) y gestión de Mi Cuenta."""
from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from sqlalchemy import desc, select

from app.auth import member_required
from app.extensions import db
from app.models import Memory
from app.services import (
    AuthError,
    authenticate_user,
    change_own_password,
    log_activity,
    update_own_profile,
)

auth_bp = Blueprint("auth", __name__)


def _safe_next_url(raw_next: str | None) -> str:
    if not raw_next:
        return url_for("public.feed")
    parsed = urlparse(raw_next)
    if parsed.scheme or parsed.netloc or not raw_next.startswith("/") or raw_next.startswith("//"):
        return url_for("public.feed")
    return raw_next


@auth_bp.route("/iniciar-sesion", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("public.feed"))

    next_url = request.args.get("next") or request.form.get("next") or ""
    if request.method == "POST":
        identifier = request.form.get("identifier", "")
        password = request.form.get("password", "")
        remember = request.form.get("remember") == "on"
        client_ip = (request.headers.get("X-Forwarded-For", "").split(",")[0].strip() or request.remote_addr or "")

        try:
            user = authenticate_user(identifier, password, client_ip=client_ip)
            login_user(user, remember=remember)
            flash(f"¡Qué alegría verte de nuevo, {user.display_name}!", "success")
            return redirect(_safe_next_url(next_url))
        except AuthError as exc:
            flash(exc.message, "error")
            return render_template("auth/login.html", identifier=identifier, next_url=next_url), exc.status_code

    return render_template("auth/login.html", identifier="", next_url=next_url)


@auth_bp.route("/cerrar-sesion", methods=["POST"])
@member_required
def logout():
    log_activity(
        action="auth.logout",
        actor_id=current_user.id,
        entity_type="user",
        entity_id=current_user.id,
        details=f"Cierre de sesión de '{current_user.username}'.",
        commit=True,
    )
    logout_user()
    flash("Has cerrado sesión correctamente. Puedes seguir recorriendo la versión pública del álbum.", "info")
    return redirect(url_for("public.welcome"))


@auth_bp.route("/mi-cuenta")
@member_required
def account():
    my_drafts = list(
        db.session.scalars(
            select(Memory)
            .where(
                Memory.author_id == current_user.id,
                Memory.is_deleted.is_(False),
                Memory.status.in_(["draft", "private"]),
            )
            .order_by(desc(Memory.updated_at))
        ).all()
    )
    my_published_count = (
        db.session.query(Memory.id)
        .filter(Memory.author_id == current_user.id, Memory.is_deleted.is_(False), Memory.status == "published")
        .count()
    )
    return render_template(
        "auth/account.html",
        my_drafts=my_drafts,
        my_published_count=my_published_count,
    )


@auth_bp.route("/mi-cuenta/perfil", methods=["POST"])
@member_required
def update_profile():
    try:
        update_own_profile(
            current_user,
            display_name=request.form.get("display_name", ""),
            bio=request.form.get("bio", ""),
            avatar_color=request.form.get("avatar_color", current_user.avatar_color),
        )
        flash("Tu perfil se ha actualizado con éxito.", "success")
    except AuthError as exc:
        flash(exc.message, "error")
    return redirect(url_for("auth.account"))


@auth_bp.route("/mi-cuenta/password", methods=["POST"])
@member_required
def update_password():
    current_pw = request.form.get("current_password", "")
    new_pw = request.form.get("new_password", "")
    confirm_pw = request.form.get("confirm_password", "")

    if new_pw != confirm_pw:
        flash("La nueva contraseña y su confirmación no coinciden.", "error")
        return redirect(url_for("auth.account"))

    try:
        change_own_password(current_user, current_pw, new_pw)
        flash("Tu contraseña ha sido actualizada de forma segura.", "success")
    except AuthError as exc:
        flash(exc.message, "error")
    return redirect(url_for("auth.account"))
