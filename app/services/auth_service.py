"""Servicios de autenticación, control de intentos de inicio de sesión y gestión de las 3 cuentas privadas."""
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from flask import current_app
from sqlalchemy import func, select

from app.extensions import db
from app.models import User
from app.services.audit_service import log_activity
from app.utils.validation import sanitize_hex_color, validate_email_optional, validate_password_strength, validate_username


class AuthError(Exception):
    """Error de autenticación o validación de cuentas."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


# Ventana deslizante en memoria por IP para complementar el bloqueo por cuenta en base de datos
_IP_FAILED_ATTEMPTS: dict[str, deque[datetime]] = defaultdict(deque)


def reset_ip_rate_limits() -> None:
    """Limpia el estado de intentos por IP (útil en pruebas unitarias)."""
    _IP_FAILED_ATTEMPTS.clear()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _prune_ip_attempts(ip: str, window_minutes: int) -> deque[datetime]:
    attempts = _IP_FAILED_ATTEMPTS[ip]
    cutoff = _utcnow() - timedelta(minutes=window_minutes)
    while attempts and attempts[0] < cutoff:
        attempts.popleft()
    return attempts


def authenticate_user(identifier: str, password: str, client_ip: str = "") -> User:
    max_attempts = int(current_app.config.get("LOGIN_MAX_ATTEMPTS", 5))
    lockout_minutes = int(current_app.config.get("LOGIN_LOCKOUT_MINUTES", 15))

    if client_ip:
        ip_attempts = _prune_ip_attempts(client_ip, lockout_minutes)
        if len(ip_attempts) >= max_attempts * 2:
            raise AuthError(
                f"Demasiados intentos fallidos desde tu conexión. Espera {lockout_minutes} minutos antes de volver a intentarlo.",
                status_code=429,
            )

    ident = (identifier or "").strip().lower()
    if not ident or not password:
        raise AuthError("Introduce tu usuario y contraseña.", status_code=400)

    user = db.session.scalar(
        select(User).where((func.lower(User.username) == ident) | (func.lower(User.email) == ident))
    )

    if user and user.is_locked():
        raise AuthError(
            f"Esta cuenta está temporalmente bloqueada por demasiados intentos fallidos. Intenta nuevamente en {lockout_minutes} minutos.",
            status_code=429,
        )

    if user is None or not user.check_password(password):
        if client_ip:
            _IP_FAILED_ATTEMPTS[client_ip].append(_utcnow())
        if user is not None:
            user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
            if user.failed_login_attempts >= max_attempts:
                user.locked_until = _utcnow() + timedelta(minutes=lockout_minutes)
                log_activity(
                    action="auth.account_locked",
                    actor_id=user.id,
                    entity_type="user",
                    entity_id=user.id,
                    details=f"Cuenta '{user.username}' bloqueada temporalmente tras {user.failed_login_attempts} intentos fallidos.",
                )
            db.session.commit()
        raise AuthError("Usuario o contraseña incorrectos.", status_code=401)

    if not user.is_active:
        log_activity(
            action="auth.disabled_login_attempt",
            actor_id=user.id,
            entity_type="user",
            entity_id=user.id,
            details=f"Intento de acceso sobre cuenta desactivada '{user.username}'.",
            commit=True,
        )
        raise AuthError("Tu cuenta se encuentra desactivada. Consulta con el administrador.", status_code=403)

    # Inicio de sesión válido: reiniciar contadores
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = _utcnow()
    if client_ip and client_ip in _IP_FAILED_ATTEMPTS:
        _IP_FAILED_ATTEMPTS[client_ip].clear()

    log_activity(
        action="auth.login",
        actor_id=user.id,
        entity_type="user",
        entity_id=user.id,
        details=f"Inicio de sesión correcto de '{user.username}'.",
    )
    db.session.commit()
    return user


def create_user(
    *,
    username: str,
    display_name: str,
    password: str,
    role: str = "member",
    email: str | None = None,
    avatar_color: str = "#F7E4A1",
    bio: str = "",
    actor_id: int | None = None,
    enforce_private_limit: bool = True,
) -> User:
    clean_username = (username or "").strip().lower()
    err = validate_username(clean_username)
    if err:
        raise AuthError(err)

    clean_display = (display_name or "").strip()
    if len(clean_display) < 2 or len(clean_display) > 80:
        raise AuthError("El nombre visible debe tener entre 2 y 80 caracteres.")

    err = validate_password_strength(password)
    if err:
        raise AuthError(err)

    clean_email = (email or "").strip().lower() or None
    err = validate_email_optional(clean_email)
    if err:
        raise AuthError(err)

    if role not in ("admin", "member"):
        raise AuthError("Rol no válido.")

    if enforce_private_limit:
        max_accounts = int(current_app.config.get("MAX_PRIVATE_ACCOUNTS", 3))
        total_accounts = db.session.query(User.id).count()
        if total_accounts >= max_accounts:
            raise AuthError(
                f"El álbum está configurado para un máximo de {max_accounts} cuentas privadas (1 administrador y 2 miembros)."
            )

    if role == "admin":
        existing_admin = db.session.scalar(select(User).where(User.role == "admin"))
        if existing_admin is not None:
            raise AuthError("Ya existe un administrador principal en el álbum.")

    if db.session.scalar(select(User).where(func.lower(User.username) == clean_username)):
        raise AuthError("Ese nombre de usuario ya está en uso.")
    if clean_email and db.session.scalar(select(User).where(func.lower(User.email) == clean_email)):
        raise AuthError("Ese correo electrónico ya está asociado a otra cuenta.")

    user = User(
        username=clean_username,
        display_name=clean_display,
        email=clean_email,
        role=role,
        is_active_account=True,
        avatar_color=sanitize_hex_color(avatar_color, "#F7E4A1"),
        bio=(bio or "").strip()[:280],
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    log_activity(
        action="admin.user_created",
        actor_id=actor_id,
        entity_type="user",
        entity_id=user.id,
        details=f"Cuenta creada: '{user.username}' ({user.role}).",
    )
    db.session.commit()
    return user


def update_user_by_admin(
    target_user: User,
    *,
    username: str,
    display_name: str,
    email: str | None,
    avatar_color: str,
    bio: str,
    actor_id: int,
) -> User:
    clean_username = (username or "").strip().lower()
    err = validate_username(clean_username)
    if err:
        raise AuthError(err)

    clean_display = (display_name or "").strip()
    if len(clean_display) < 2 or len(clean_display) > 80:
        raise AuthError("El nombre visible debe tener entre 2 y 80 caracteres.")

    clean_email = (email or "").strip().lower() or None
    err = validate_email_optional(clean_email)
    if err:
        raise AuthError(err)

    dup_user = db.session.scalar(
        select(User).where(func.lower(User.username) == clean_username, User.id != target_user.id)
    )
    if dup_user:
        raise AuthError("Ese nombre de usuario ya pertenece a otra cuenta.")

    if clean_email:
        dup_email = db.session.scalar(
            select(User).where(func.lower(User.email) == clean_email, User.id != target_user.id)
        )
        if dup_email:
            raise AuthError("Ese correo electrónico ya pertenece a otra cuenta.")

    old_username = target_user.username
    target_user.username = clean_username
    target_user.display_name = clean_display
    target_user.email = clean_email
    target_user.avatar_color = sanitize_hex_color(avatar_color, target_user.avatar_color)
    target_user.bio = (bio or "").strip()[:280]

    details = f"Cuenta actualizada: '{target_user.username}'."
    if old_username != clean_username:
        details = f"Nombre de usuario cambiado de '{old_username}' a '{clean_username}'."

    log_activity(
        action="admin.user_updated",
        actor_id=actor_id,
        entity_type="user",
        entity_id=target_user.id,
        details=details,
    )
    db.session.commit()
    return target_user


def toggle_user_active(target_user: User, active: bool, actor_id: int) -> User:
    if target_user.id == actor_id and not active:
        raise AuthError("No puedes desactivar tu propia cuenta de administrador.")
    if target_user.is_admin and not active:
        raise AuthError("No se puede desactivar la cuenta del administrador principal.")

    target_user.is_active_account = bool(active)
    if active:
        target_user.failed_login_attempts = 0
        target_user.locked_until = None

    log_activity(
        action="admin.user_reactivated" if active else "admin.user_deactivated",
        actor_id=actor_id,
        entity_type="user",
        entity_id=target_user.id,
        details=f"Cuenta '{target_user.username}' {'reactivada' if active else 'desactivada'}.",
    )
    db.session.commit()
    return target_user


def reset_user_password(target_user: User, new_password: str, actor_id: int) -> None:
    err = validate_password_strength(new_password)
    if err:
        raise AuthError(err)

    target_user.set_password(new_password)
    target_user.failed_login_attempts = 0
    target_user.locked_until = None

    log_activity(
        action="admin.password_reset",
        actor_id=actor_id,
        entity_type="user",
        entity_id=target_user.id,
        details=f"Contraseña restablecida para '{target_user.username}'.",
    )
    db.session.commit()


def update_own_profile(user: User, *, display_name: str, bio: str, avatar_color: str) -> User:
    clean_display = (display_name or "").strip()
    if len(clean_display) < 2 or len(clean_display) > 80:
        raise AuthError("El nombre visible debe tener entre 2 y 80 caracteres.")
    user.display_name = clean_display
    user.bio = (bio or "").strip()[:280]
    user.avatar_color = sanitize_hex_color(avatar_color, user.avatar_color)
    db.session.commit()
    return user


def change_own_password(user: User, current_password: str, new_password: str) -> None:
    if not user.check_password(current_password):
        raise AuthError("Tu contraseña actual no coincide.")
    err = validate_password_strength(new_password)
    if err:
        raise AuthError(err)
    user.set_password(new_password)
    log_activity(
        action="auth.password_changed",
        actor_id=user.id,
        entity_type="user",
        entity_id=user.id,
        details="El usuario actualizó su propia contraseña.",
    )
    db.session.commit()
