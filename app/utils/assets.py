"""Registro dinámico de recursos gráficos (disponibles y pendientes), música real y efectos sonoros opcionales."""
import re
from pathlib import Path
from urllib.parse import quote
from flask import current_app

# Catálogo oficial alineado con ASSET_MANIFEST.md
PENDING_OR_OPTIONAL_ASSETS = {
    # Fondos
    "bg_paper_main": "backgrounds/paper-main.webp",
    "bg_paper_main_mobile": "backgrounds/paper-main-mobile.webp",
    "bg_paper_butter": "backgrounds/paper-butter.webp",
    "bg_paper_pink": "backgrounds/paper-pink.webp",
    "bg_paper_lavender": "backgrounds/paper-lavender.webp",
    "bg_paper_gingham": "backgrounds/paper-gingham.webp",
    # Texturas
    "tex_torn_edge": "textures/torn-paper-edge.png",
    "tex_paper_grain": "textures/paper-grain.webp",
    "tex_paper_folded": "textures/paper-folded.webp",
    # Marcos Polaroid
    "frame_classic": "frames/frame-polaroid-classic.png",
    "frame_butter": "frames/frame-polaroid-butter.png",
    "frame_pink": "frames/frame-polaroid-pink.png",
    # Decoraciones
    "washi_yellow": "decorations/washi-tape-yellow.png",
    "washi_pink": "decorations/washi-tape-pink.png",
    "washi_sage": "decorations/washi-tape-sage.png",
    "label_paper": "decorations/label-paper-blank.png",
    "label_butter": "decorations/label-butter-blank.png",
    "stamp_heart": "decorations/stamp-heart.png",
    "stamp_flower": "decorations/stamp-flower.png",
    "cat_sleeping": "decorations/cat-sleeping.png",
    "cat_peeking": "decorations/cat-peeking.png",
    "flowers_corner": "decorations/flowers-corner.png",
    "heart_doodle": "decorations/heart-doodle.png",
    "arrow_doodle": "decorations/arrow-doodle.png",
    "dotted_trail": "decorations/dotted-trail.png",
    "tiny_sparkles": "decorations/tiny-sparkles.png",
    "friendship_ribbon": "decorations/friendship-ribbon.png",
    # Sticker pendiente
    "sticker_leaf_sprig": "stickers/leaf-sprig.png",
}

ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".ogg", ".wav", ".m4a", ".webm"}
ALLOWED_PROTAGONIST_IMAGE_EXTENSIONS = (".webp", ".jpg", ".jpeg", ".png")
PROTAGONIST_SLUGS = ("huascar", "hallima", "jalima", "melanie")
SFX_SLOTS = ("page-flip", "camera-shutter", "letter-open")
SFX_FILENAME_MARKERS = ("rustling-paper", "page-flip", "page_flip", "camera-shutter", "letter-open", "sfx")


def _assets_root() -> Path:
    return Path(current_app.static_folder) / "assets"


def get_project_music_dir() -> Path:
    """Directorio `Music/` en la raíz del proyecto donde el usuario agrega pistas locales."""
    project_root = Path(current_app.static_folder).resolve().parent
    for candidate_name in ("Music", "music"):
        candidate = project_root / candidate_name
        if candidate.is_dir():
            return candidate
    return project_root / "Music"


def _humanize_audio_title(filename: str) -> str:
    """Convierte el nombre real del archivo de audio en un título legible sin inventar nombres ficticios."""
    stem = Path(filename).stem
    # Retirar únicamente sufijos numéricos de catálogo al final (ej. -654389)
    stem = re.sub(r"[-_]\d{4,}$", "", stem).strip()
    words = [w for w in re.split(r"[-_\s]+", stem) if w]
    if not words:
        return Path(filename).stem
    return " ".join(w.capitalize() for w in words)


def asset_exists(relative_path: str) -> bool:
    """Devuelve True si el recurso en `static/assets/<relative_path>` existe y no está vacío."""
    clean = relative_path.replace("\\", "/").lstrip("/")
    if ".." in Path(clean).parts:
        return False
    target = _assets_root() / clean
    return target.is_file() and target.stat().st_size > 0


def get_asset_availability() -> dict[str, bool]:
    """Mapa clave -> disponible para activar automáticamente recursos pendientes al incorporarlos."""
    return {key: asset_exists(rel) for key, rel in PENDING_OR_OPTIONAL_ASSETS.items()}


def get_available_music_tracks() -> list[dict]:
    """Descubre únicamente pistas de audio reales (>1 KB) en `Music/` y `static/assets/music/`."""
    available: list[dict] = []
    seen_names: set[str] = set()

    # 1. Carpeta `Music/` en la raíz del proyecto (ubicación real del audio proporcionado por el usuario)
    root_music_dir = get_project_music_dir()
    if root_music_dir.is_dir():
        for file_path in sorted(root_music_dir.iterdir(), key=lambda p: p.name.lower()):
            lower_name = file_path.name.lower()
            if any(marker in lower_name for marker in SFX_FILENAME_MARKERS):
                continue
            if (
                file_path.is_file()
                and file_path.suffix.lower() in ALLOWED_AUDIO_EXTENSIONS
                and file_path.stat().st_size > 1024
            ):
                key = file_path.name.lower()
                if key in seen_names:
                    continue
                seen_names.add(key)
                available.append(
                    {
                        "id": f"root-{len(available) + 1}",
                        "title": _humanize_audio_title(file_path.name),
                        "filename": file_path.name,
                        "source": "Music/",
                        "size_bytes": file_path.stat().st_size,
                        "url": f"/media/music/{quote(file_path.name)}",
                    }
                )

    # 2. Carpeta `static/assets/music/` para pistas adicionales futuras
    static_music_dir = _assets_root() / "music"
    if static_music_dir.is_dir():
        for file_path in sorted(static_music_dir.iterdir(), key=lambda p: p.name.lower()):
            if (
                file_path.is_file()
                and file_path.suffix.lower() in ALLOWED_AUDIO_EXTENSIONS
                and file_path.stat().st_size > 1024
            ):
                key = file_path.name.lower()
                if key in seen_names:
                    continue
                seen_names.add(key)
                available.append(
                    {
                        "id": f"static-{len(available) + 1}",
                        "title": _humanize_audio_title(file_path.name),
                        "filename": file_path.name,
                        "source": "static/assets/music/",
                        "size_bytes": file_path.stat().st_size,
                        "url": f"/static/assets/music/{quote(file_path.name)}",
                    }
                )

    return available


def get_available_sfx() -> dict[str, str]:
    """Descubre únicamente efectos sonoros reales existentes en `static/assets/sfx/` (sin inventar audio)."""
    sfx_dir = _assets_root() / "sfx"
    if not sfx_dir.is_dir():
        return {}
    found: dict[str, str] = {}
    for slot in SFX_SLOTS:
        for ext in (".mp3", ".ogg", ".wav", ".m4a", ".webm"):
            candidate = sfx_dir / f"{slot}{ext}"
            if candidate.is_file() and candidate.stat().st_size > 256:
                found[slot] = f"/static/assets/sfx/{quote(candidate.name)}"
                break
    return found


def get_protagonist_photos() -> dict[str, str | None]:
    """Comprueba si existen fotografías reales dedicadas a cada protagonista en `static/protagonists/`.

    Nunca inventa ni sustituye retratos por fotografías aleatorias del álbum: si no existe un
    archivo real (`huascar.*`, `jalima.*`, `melanie.*`), devuelve `None` para mostrar el marco
    ilustrado artesanal del scrapbook.
    """
    protagonists_dir = Path(current_app.static_folder) / "protagonists"
    result: dict[str, str | None] = {slug: None for slug in PROTAGONIST_SLUGS}
    if not protagonists_dir.is_dir():
        return result
    for slug in PROTAGONIST_SLUGS:
        for ext in ALLOWED_PROTAGONIST_IMAGE_EXTENSIONS:
            candidate = protagonists_dir / f"{slug}{ext}"
            if candidate.is_file() and candidate.stat().st_size > 256:
                result[slug] = f"/static/protagonists/{quote(candidate.name)}"
                break
    return result
