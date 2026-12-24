"""Utilidades compartidas de Nuestra Historia."""
from app.utils.assets import (
    ALLOWED_AUDIO_EXTENSIONS,
    asset_exists,
    get_asset_availability,
    get_available_music_tracks,
    get_available_sfx,
    get_project_music_dir,
)
from app.utils.dates import format_date_es, format_datetime_es, parse_iso_date
from app.utils.qr import generate_qr_matrix, generate_qr_svg
from app.utils.validation import (
    parse_tags_input,
    sanitize_hex_color,
    slugify,
    validate_email_optional,
    validate_password_strength,
    validate_username,
)

__all__ = [
    "asset_exists",
    "get_asset_availability",
    "get_available_music_tracks",
    "format_date_es",
    "format_datetime_es",
    "parse_iso_date",
    "generate_qr_matrix",
    "generate_qr_svg",
    "parse_tags_input",
    "sanitize_hex_color",
    "slugify",
    "validate_email_optional",
    "validate_password_strength",
    "validate_username",
]
