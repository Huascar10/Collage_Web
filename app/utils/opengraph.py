"""Utilidades Open Graph, Twitter Cards y generación de tarjetas 1200x630 JPEG optimizadas para WhatsApp."""
from __future__ import annotations

import hashlib
import os
import re
from io import BytesIO
from pathlib import Path
from urllib.parse import urljoin, urlparse

from flask import current_app, has_request_context, request
from PIL import Image, ImageDraw, ImageFilter, ImageOps

OG_WIDTH = 1200
OG_HEIGHT = 630
# WhatsApp descarta silenciosamente imágenes og:image mayores a 300 KB; usamos 260 KB como techo seguro.
OG_MAX_BYTES = 260_000
DEFAULT_COVER_REL_PATH = "assets/branding/cover-social.jpg"
FALLBACK_COVER_REL_PATH = "assets/branding/cover-social.webp"

_COVER_VERSION_CACHE: dict[tuple[str, int, int], str] = {}
_BACKDROP_CACHE: dict[str, Image.Image] = {}
_WASHI_CACHE: dict[str, Image.Image] = {}


def get_public_base_url() -> str:
    """Resuelve la URL base canónica (HTTPS en producción).

    Prioridad:
    1. `PUBLIC_BASE_URL` en configuración / entorno.
    2. `RENDER_EXTERNAL_URL` (inyectada automáticamente por Render con HTTPS).
    3. `request.url_root`, respetando `X-Forwarded-Proto: https` detrás de proxies inversos.
    """
    configured = (current_app.config.get("PUBLIC_BASE_URL") or "").strip().rstrip("/")
    if configured:
        return configured

    render_url = (os.getenv("RENDER_EXTERNAL_URL") or "").strip().rstrip("/")
    if render_url:
        return render_url

    if has_request_context():
        root = request.url_root.rstrip("/")
        forwarded_proto = (request.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
        if forwarded_proto == "https" and root.startswith("http://"):
            root = "https://" + root[len("http://"):]
        return root

    return ""


def build_public_url(path: str = "/") -> str:
    """Construye una URL absoluta limpia respetando la base pública canónica."""
    raw = (path or "/").strip()
    if raw.startswith(("http://", "https://")):
        return raw

    base = get_public_base_url()
    clean_path = raw if raw.startswith("/") else f"/{raw}"
    if not base:
        return clean_path
    return urljoin(base + "/", clean_path.lstrip("/"))


def get_cover_asset_path(static_folder: str | Path | None = None) -> tuple[Path, str]:
    """Devuelve la ruta en disco y el MIME oficial de la portada Open Graph (JPEG preferido para WhatsApp)."""
    root = Path(static_folder or current_app.static_folder)
    jpg_path = root / DEFAULT_COVER_REL_PATH
    if jpg_path.is_file() and jpg_path.stat().st_size > 0:
        return jpg_path, "image/jpeg"
    webp_path = root / FALLBACK_COVER_REL_PATH
    return webp_path, "image/webp"


def get_cover_version_token(static_folder: str | Path | None = None) -> str:
    """Hash corto estable de la portada social para invalidar caché de WhatsApp al actualizarla."""
    cover_path, _ = get_cover_asset_path(static_folder)
    try:
        st = cover_path.stat()
    except OSError:
        return "1"

    cache_key = (str(cover_path), st.st_mtime_ns, st.st_size)
    cached = _COVER_VERSION_CACHE.get(cache_key)
    if cached:
        return cached

    digest = hashlib.sha256(cover_path.read_bytes()).hexdigest()[:10]
    _COVER_VERSION_CACHE.clear()
    _COVER_VERSION_CACHE[cache_key] = digest
    return digest


def get_default_cover_url() -> str:
    """URL absoluta de la portada social oficial en JPEG con parámetro de versión anti-caché."""
    cover_path, _ = get_cover_asset_path()
    rel = DEFAULT_COVER_REL_PATH if cover_path.suffix.lower() in (".jpg", ".jpeg") else FALLBACK_COVER_REL_PATH
    token = get_cover_version_token()
    return build_public_url(f"/static/{rel}?v={token}")


def clean_og_text(text: str | None, *, max_len: int = 160, fallback: str = "") -> str:
    """Normaliza saltos de línea y recorta limpiamente a límite de palabra para meta tags."""
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    if not cleaned:
        cleaned = re.sub(r"\s+", " ", (fallback or "")).strip()
    if len(cleaned) <= max_len:
        return cleaned
    cut = cleaned[: max(1, max_len - 1)].rsplit(" ", 1)[0].rstrip(" ,;:-")
    if not cut:
        cut = cleaned[: max(1, max_len - 1)].rstrip()
    return f"{cut}…"


def extract_display_domain(url: str) -> str:
    """Extrae el dominio legible (sin protocolo) para mostrar en la vista previa estilo WhatsApp."""
    parsed = urlparse(url or "")
    return parsed.netloc or "nuestra-historia.app"


def build_og_metadata(
    *,
    title: str | None = None,
    description: str | None = None,
    path: str | None = None,
    og_type: str = "website",
    image_path: str | None = None,
    image_type: str | None = None,
    image_width: int = OG_WIDTH,
    image_height: int = OG_HEIGHT,
    image_alt: str | None = None,
    site_settings: dict | None = None,
    robots: str | None = None,
    published_time: str | None = None,
    modified_time: str | None = None,
    author: str | None = None,
) -> dict:
    """Construye el diccionario completo de metadatos Open Graph + Twitter Card para base.html."""
    settings = site_settings or {}
    site_name = (settings.get("album_title") or "Nuestra Historia").strip()
    default_subtitle = (
        settings.get("album_subtitle")
        or "Tres personas, cientos de recuerdos y una historia que sigue creciendo."
    ).strip()

    resolved_path = path if path is not None else (request.path if has_request_context() else "/")
    canonical_url = build_public_url(resolved_path)

    if image_path:
        image_url = build_public_url(image_path)
        resolved_image_type = image_type or _guess_mime_from_url(image_url)
    else:
        image_url = get_default_cover_url()
        _, default_mime = get_cover_asset_path()
        resolved_image_type = image_type or default_mime

    final_title = clean_og_text(title, max_len=95, fallback=site_name)
    final_description = clean_og_text(description, max_len=165, fallback=default_subtitle)
    final_alt = clean_og_text(
        image_alt,
        max_len=140,
        fallback=f"Portada del álbum {site_name} — Huáscar, Hallima y Melanie",
    )

    return {
        "type": og_type or "website",
        "locale": "es_ES",
        "locale_alternate": "es_LA",
        "site_name": site_name,
        "title": final_title,
        "description": final_description,
        "url": canonical_url,
        "domain": extract_display_domain(canonical_url),
        "image": image_url,
        "image_secure_url": image_url if image_url.startswith("https://") else "",
        "image_type": resolved_image_type,
        "image_width": int(image_width),
        "image_height": int(image_height),
        "image_alt": final_alt,
        "twitter_card": "summary_large_image",
        "robots": robots or "",
        "published_time": published_time or "",
        "modified_time": modified_time or "",
        "author": author or "",
    }


def _guess_mime_from_url(url: str) -> str:
    lower_path = urlparse(url).path.lower()
    if lower_path.endswith((".jpg", ".jpeg")):
        return "image/jpeg"
    if lower_path.endswith(".png"):
        return "image/png"
    if lower_path.endswith(".webp"):
        return "image/webp"
    return "image/jpeg"


def _load_scrapbook_backdrop(static_folder: Path) -> Image.Image:
    cache_key = str(static_folder)
    cached = _BACKDROP_CACHE.get(cache_key)
    if cached is not None:
        return cached.copy()

    paper_path = static_folder / "assets" / "backgrounds" / "paper-main.webp"
    if paper_path.is_file():
        try:
            with Image.open(paper_path) as bg:
                fitted = bg.convert("RGB").resize((OG_WIDTH, OG_HEIGHT), Image.Resampling.LANCZOS)
            _BACKDROP_CACHE[cache_key] = fitted
            return fitted.copy()
        except Exception:
            pass

    # Respaldo crema artesanal si faltase paper-main.webp
    fallback = Image.new("RGB", (OG_WIDTH, OG_HEIGHT), (254, 244, 205))
    draw = ImageDraw.Draw(fallback)
    draw.rectangle([18, 18, OG_WIDTH - 19, OG_HEIGHT - 19], outline=(196, 173, 138), width=2)
    _BACKDROP_CACHE[cache_key] = fallback
    return fallback.copy()


def _load_washi_tape(static_folder: Path) -> Image.Image | None:
    cache_key = str(static_folder)
    if cache_key in _WASHI_CACHE:
        return _WASHI_CACHE[cache_key].copy()

    washi_path = static_folder / "assets" / "decorations" / "washi-tape-yellow.png"
    if not washi_path.is_file():
        return None
    try:
        with Image.open(washi_path) as tape:
            rgba = tape.convert("RGBA")
            rgba.thumbnail((220, 64), Image.Resampling.LANCZOS)
            _WASHI_CACHE[cache_key] = rgba
            return rgba.copy()
    except Exception:
        return None


def _encode_whatsapp_jpeg(image: Image.Image, *, max_bytes: int = OG_MAX_BYTES) -> bytes:
    """Codifica una imagen RGB en JPEG baseline optimizado garantizando peso < 300 KB para WhatsApp."""
    rgb = image.convert("RGB")
    last_bytes = b""
    for quality in (86, 82, 76, 70, 64, 56, 48):
        buf = BytesIO()
        rgb.save(buf, format="JPEG", quality=quality, optimize=True, progressive=False)
        data = buf.getvalue()
        last_bytes = data
        if len(data) <= max_bytes:
            return data
    return last_bytes


def render_memory_og_card_jpeg(photo_bytes: bytes, *, static_folder: str | Path | None = None) -> bytes:
    """Compone una tarjeta Open Graph 1200x630 JPEG (< 260 KB) con la fotografía real montada estilo Polaroid.

    Preserva íntegra la proporción de fotos horizontales, cuadradas y verticales (sin recortar rostros)
    sobre el papel acuarela oficial del álbum.
    """
    root = Path(static_folder or current_app.static_folder)
    with Image.open(BytesIO(photo_bytes)) as src:
        oriented = ImageOps.exif_transpose(src)
        if oriented.mode not in ("RGB", "RGBA"):
            oriented = oriented.convert("RGB")
        if oriented.mode == "RGBA":
            ivory_bg = Image.new("RGB", oriented.size, (255, 252, 239))
            ivory_bg.paste(oriented, mask=oriented.split()[3])
            photo = ivory_bg
        else:
            photo = oriented.copy()

    canvas = _load_scrapbook_backdrop(root).convert("RGBA")

    # Área generosa de la fotografía dentro del marco Polaroid (sin recortar proporciones originales)
    max_photo_w = 880
    max_photo_h = 460
    contained = ImageOps.contain(photo, (max_photo_w, max_photo_h), method=Image.Resampling.LANCZOS)
    pw, ph = contained.size

    pad_side = 20
    pad_top = 20
    pad_bottom = 48
    card_w = pw + pad_side * 2
    card_h = ph + pad_top + pad_bottom

    card_x = (OG_WIDTH - card_w) // 2
    card_y = (OG_HEIGHT - card_h) // 2 + 4

    # Sombra cálida suave en marrón (#5B3E26) coherente con DESIGN_SYSTEM.md
    shadow_layer = Image.new("RGBA", (OG_WIDTH, OG_HEIGHT), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow_layer)
    shadow_draw.rounded_rectangle(
        [card_x + 4, card_y + 10, card_x + card_w + 4, card_y + card_h + 10],
        radius=12,
        fill=(91, 62, 38, 62),
    )
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=14))
    canvas = Image.alpha_composite(canvas, shadow_layer)

    # Tarjeta Polaroid en marfil (#FFFCEF) con contorno fino marrón traslúcido
    card_layer = Image.new("RGBA", (OG_WIDTH, OG_HEIGHT), (0, 0, 0, 0))
    card_draw = ImageDraw.Draw(card_layer)
    card_draw.rounded_rectangle(
        [card_x, card_y, card_x + card_w, card_y + card_h],
        radius=10,
        fill=(255, 252, 239, 255),
        outline=(121, 86, 56, 74),
        width=2,
    )
    canvas = Image.alpha_composite(canvas, card_layer)

    # Incrustar la fotografía real centrada dentro de la ventana Polaroid
    photo_x = card_x + pad_side
    photo_y = card_y + pad_top
    canvas.paste(contained.convert("RGBA"), (photo_x, photo_y))

    # Marco interior sutil alrededor de la foto
    inner_border = Image.new("RGBA", (OG_WIDTH, OG_HEIGHT), (0, 0, 0, 0))
    inner_draw = ImageDraw.Draw(inner_border)
    inner_draw.rectangle(
        [photo_x, photo_y, photo_x + pw - 1, photo_y + ph - 1],
        outline=(121, 86, 56, 48),
        width=1,
    )
    canvas = Image.alpha_composite(canvas, inner_border)

    # Cinta washi superior centrada (si el recurso existe)
    washi = _load_washi_tape(root)
    if washi is not None:
        wx = (OG_WIDTH - washi.width) // 2
        wy = max(6, card_y - int(washi.height * 0.42))
        washi_layer = Image.new("RGBA", (OG_WIDTH, OG_HEIGHT), (0, 0, 0, 0))
        washi_layer.paste(washi, (wx, wy), washi)
        canvas = Image.alpha_composite(canvas, washi_layer)

    return _encode_whatsapp_jpeg(canvas, max_bytes=OG_MAX_BYTES)
