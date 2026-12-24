"""Registro dinámico de recursos gráficos (disponibles y pendientes) y pistas de música."""
from pathlib import Path
from flask import current_app

# Catálogo oficial alineado con ASSET_MANIFEST.md
PENDING_OR_OPTIONAL_ASSETS = {
    # Fondos
    "bg_paper_main": "backgrounds/paper-main.webp",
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

EXPECTED_MUSIC_TRACKS = [
    {"id": "welcome", "filename": "welcome.mp3", "title": "Bienvenida", "mood": "Suave e instrumental"},
    {"id": "memories-01", "filename": "memories-01.mp3", "title": "Tarde de recuerdos I", "mood": "Nostálgica"},
    {"id": "memories-02", "filename": "memories-02.mp3", "title": "Tarde de recuerdos II", "mood": "Cálida"},
]


def _assets_root() -> Path:
    return Path(current_app.static_folder) / "assets"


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
    """Devuelve únicamente pistas reales existentes y no vacías en `static/assets/music/`."""
    music_dir = _assets_root() / "music"
    available: list[dict] = []
    for item in EXPECTED_MUSIC_TRACKS:
        file_path = music_dir / item["filename"]
        if file_path.is_file() and file_path.stat().st_size > 1024:
            available.append(
                {
                    "id": item["id"],
                    "title": item["title"],
                    "mood": item["mood"],
                    "url": f"/static/assets/music/{item['filename']}",
                }
            )
    return available
