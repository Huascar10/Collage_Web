"""Servicios de auditoría (ActivityLog), ajustes globales y categorías iniciales."""
from flask import has_request_context, request
from sqlalchemy import select

from app.extensions import db
from app.models import ActivityLog, Category, SiteSetting
from app.utils.validation import slugify

DEFAULT_SETTINGS = {
    "album_title": "Nuestra Historia",
    "album_subtitle": "Tres personas, cientos de recuerdos y una historia que sigue creciendo.",
    "welcome_note": "Un lugar para guardar todo lo que no queremos olvidar.",
    "public_notice": "Esta versión pública es de solo lectura. No compartas aquí datos sensibles.",
    "featured_cover_caption": "Nuestros mejores capítulos, guardados en papel digital.",
}

DEFAULT_CATEGORIES = [
    ("Viajes y escapadas", "Aventuras, rutas y lugares que nos marcaron.", "#B7C9A8", 1),
    ("Risas y anécdotas", "Esos días en los que no pudimos parar de reír.", "#F7E4A1", 2),
    ("Celebraciones", "Cumpleaños, logros y brindis inolvidables.", "#F8D7DA", 3),
    ("Momentos cotidianos", "Cafés, tardes tranquilas y pequeños instantes.", "#FEF4CD", 4),
    ("Aniversarios e hitos", "Fechas clave de nuestra amistad.", "#EFD580", 5),
    ("Cartas y notas", "Palabras bonitas y dedicatorias para el futuro.", "#F8D7DA", 6),
]


def _client_ip() -> str:
    if not has_request_context():
        return ""
    forwarded = request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
    return (forwarded or request.remote_addr or "")[:64]


def log_activity(
    action: str,
    actor_id: int | None = None,
    entity_type: str = "system",
    entity_id: int | None = None,
    details: str = "",
    commit: bool = False,
) -> ActivityLog:
    entry = ActivityLog(
        actor_id=actor_id,
        action=action[:80],
        entity_type=entity_type[:40],
        entity_id=entity_id,
        details=(details or "")[:500],
        ip_address=_client_ip(),
    )
    db.session.add(entry)
    if commit:
        db.session.commit()
    return entry


def get_site_settings() -> dict[str, str]:
    values = dict(DEFAULT_SETTINGS)
    try:
        rows = db.session.scalars(select(SiteSetting)).all()
        for row in rows:
            values[row.key] = row.value
    except Exception:
        # Durante inicialización temprana antes de crear tablas
        pass
    return values


def update_site_settings(updates: dict[str, str], actor_id: int) -> dict[str, str]:
    allowed = set(DEFAULT_SETTINGS.keys())
    changed_keys: list[str] = []
    for key, raw_val in updates.items():
        if key not in allowed:
            continue
        cleaned = (raw_val or "").strip()[:400]
        setting = db.session.get(SiteSetting, key)
        if setting is None:
            setting = SiteSetting(key=key, value=cleaned)
            db.session.add(setting)
            changed_keys.append(key)
        elif setting.value != cleaned:
            setting.value = cleaned
            changed_keys.append(key)
    if changed_keys:
        log_activity(
            action="settings.updated",
            actor_id=actor_id,
            entity_type="settings",
            details=f"Ajustes actualizados: {', '.join(changed_keys)}",
        )
        db.session.commit()
    return get_site_settings()


def ensure_default_categories() -> int:
    """Crea las categorías iniciales si aún no existen categorías en el álbum."""
    existing_count = db.session.query(Category.id).count()
    if existing_count > 0:
        return 0
    created = 0
    for name, description, color, order in DEFAULT_CATEGORIES:
        cat = Category(
            name=name,
            slug=slugify(name, max_len=65),
            description=description,
            accent_color=color,
            sort_order=order,
            is_active=True,
        )
        db.session.add(cat)
        created += 1
    db.session.commit()
    return created
