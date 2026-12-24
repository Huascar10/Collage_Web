"""Validaciones reutilizables y normalización de textos y etiquetas."""
import re
import unicodedata

USERNAME_RE = re.compile(r"^[a-zA-Z0-9._-]{3,40}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def slugify(text: str, max_len: int = 60) -> str:
    normalized = unicodedata.normalize("NFKD", text or "")
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    cleaned = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    return cleaned[:max_len] or "item"


def parse_tags_input(raw_tags: str | list[str] | None, max_tags: int = 12) -> list[str]:
    if not raw_tags:
        return []
    if isinstance(raw_tags, list):
        pieces = raw_tags
    else:
        pieces = re.split(r"[,;\n]+", raw_tags)
    seen: set[str] = set()
    result: list[str] = []
    for piece in pieces:
        cleaned = re.sub(r"\s+", " ", str(piece).strip().lstrip("#"))
        if not cleaned:
            continue
        cleaned = cleaned[:40]
        slug = slugify(cleaned, max_len=50)
        if slug and slug not in seen:
            seen.add(slug)
            result.append(cleaned)
        if len(result) >= max_tags:
            break
    return result


def validate_username(username: str) -> str | None:
    cleaned = (username or "").strip().lower()
    if not USERNAME_RE.match(cleaned):
        return "El nombre de usuario debe tener entre 3 y 40 caracteres (letras, números, punto, guion o guion bajo)."
    return None


def validate_password_strength(password: str) -> str | None:
    if not password or len(password) < 8:
        return "La contraseña debe tener al menos 8 caracteres."
    if len(password) > 128:
        return "La contraseña es demasiado larga."
    return None


def validate_email_optional(email: str | None) -> str | None:
    if not email or not email.strip():
        return None
    if len(email.strip()) > 160 or not EMAIL_RE.match(email.strip()):
        return "El correo electrónico no tiene un formato válido."
    return None


def sanitize_hex_color(color: str | None, default: str = "#F7E4A1") -> str:
    if color and HEX_COLOR_RE.match(color.strip()):
        return color.strip().upper()
    return default
