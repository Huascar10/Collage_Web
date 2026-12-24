"""Servicio de validación segura, procesamiento y almacenamiento abstracto de fotografías."""
from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from flask import current_app
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.datastructures import FileStorage

from app.storage import get_storage_backend

# Protección contra decompression bombs
Image.MAX_IMAGE_PIXELS = 40_000_000

FORMAT_META = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
    "GIF": ("gif", "image/gif"),
}

ALLOWED_FRAME_STYLES = {"classic", "butter", "pink"}


class MediaValidationError(Exception):
    """Error de validación de una fotografía cargada por el usuario."""


def _extension_of(filename: str) -> str:
    return Path(filename or "").suffix.lower().lstrip(".")


def process_and_store_photo(
    file_storage: FileStorage,
    *,
    caption: str = "",
    frame_style: str = "classic",
) -> dict:
    """Valida extensión, MIME, tamaño, contenido real con Pillow, limpia EXIF y guarda original + miniatura."""
    if file_storage is None or not file_storage.filename:
        raise MediaValidationError("No se recibió ningún archivo de fotografía.")

    original_name = Path(file_storage.filename).name[:180]
    ext = _extension_of(original_name)
    allowed_exts = current_app.config["ALLOWED_PHOTO_EXTENSIONS"]
    if ext not in allowed_exts:
        raise MediaValidationError(
            f"Formato no permitido ({ext or 'sin extensión'}). Usa JPG, PNG, WebP o GIF."
        )

    declared_mime = (file_storage.mimetype or "").lower().strip()
    allowed_mimes = current_app.config["ALLOWED_PHOTO_MIMES"]
    if declared_mime and declared_mime not in allowed_mimes and declared_mime != "application/octet-stream":
        raise MediaValidationError(f"Tipo MIME no permitido: {declared_mime}.")

    raw_bytes = file_storage.read()
    if not raw_bytes:
        raise MediaValidationError("El archivo está vacío.")

    max_bytes = int(current_app.config.get("MAX_PHOTO_SIZE_MB", 10)) * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise MediaValidationError(
            f"La fotografía supera el tamaño máximo de {current_app.config.get('MAX_PHOTO_SIZE_MB', 10)} MB."
        )

    # Validación real del contenido de imagen
    try:
        with Image.open(BytesIO(raw_bytes)) as probe:
            detected_format = (probe.format or "").upper()
            probe.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise MediaValidationError("El archivo no es una imagen válida o está dañado.") from exc

    if detected_format not in FORMAT_META:
        raise MediaValidationError("Tipo de imagen no soportado. Usa JPG, PNG, WebP o GIF.")

    # Reapertura para leer dimensiones, corregir orientación EXIF y eliminar metadatos sensibles
    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            width, height = img.size
            min_dim = int(current_app.config.get("MIN_PHOTO_DIMENSION", 16))
            max_dim = int(current_app.config.get("MAX_PHOTO_DIMENSION", 10000))
            if width < min_dim or height < min_dim:
                raise MediaValidationError("La fotografía es demasiado pequeña.")
            if width > max_dim or height > max_dim:
                raise MediaValidationError("La fotografía supera las dimensiones máximas permitidas.")

            out_ext, out_mime = FORMAT_META[detected_format]
            is_animated_gif = detected_format == "GIF" and getattr(img, "is_animated", False)

            if is_animated_gif:
                final_bytes = raw_bytes
                final_w, final_h = width, height
                thumb_source = img.convert("RGBA")
            else:
                oriented = ImageOps.exif_transpose(img)
                # Reducir imágenes gigantes (> 2400px) preservando calidad alta y peso razonable
                if max(oriented.size) > 2400:
                    oriented.thumbnail((2400, 2400), Image.Resampling.LANCZOS)
                final_w, final_h = oriented.size

                buf = BytesIO()
                if detected_format == "JPEG":
                    if oriented.mode not in ("RGB", "L"):
                        oriented = oriented.convert("RGB")
                    oriented.save(buf, format="JPEG", quality=88, optimize=True)
                elif detected_format == "PNG":
                    oriented.save(buf, format="PNG", optimize=True)
                elif detected_format == "WEBP":
                    oriented.save(buf, format="WEBP", quality=86, method=4)
                else:
                    oriented.save(buf, format="GIF")
                final_bytes = buf.getvalue()
                thumb_source = oriented.copy()

            # Generar miniatura progresiva WebP (ancho/alto máx 720px) para muro y galería
            thumb_buf = BytesIO()
            thumb_img = thumb_source
            if thumb_img.mode not in ("RGB", "RGBA"):
                thumb_img = thumb_img.convert("RGB")
            thumb_img.thumbnail((720, 720), Image.Resampling.LANCZOS)
            thumb_img.save(thumb_buf, format="WEBP", quality=80, method=4)
            thumb_bytes = thumb_buf.getvalue()
    except MediaValidationError:
        raise
    except Exception as exc:
        raise MediaValidationError("No se pudo procesar la fotografía seleccionada.") from exc

    now = datetime.now(timezone.utc)
    unique_id = uuid4().hex
    storage_key = f"photos/{now:%Y/%m}/{unique_id}.{out_ext}"
    thumb_key = f"thumbs/{now:%Y/%m}/{unique_id}.webp"

    backend = get_storage_backend()
    saved_key = backend.save(storage_key, final_bytes, content_type=out_mime)
    saved_thumb = backend.save(thumb_key, thumb_bytes, content_type="image/webp")

    safe_frame = frame_style if frame_style in ALLOWED_FRAME_STYLES else "classic"
    return {
        "storage_key": saved_key,
        "thumb_storage_key": saved_thumb,
        "original_filename": original_name,
        "mime_type": out_mime,
        "file_size": len(final_bytes),
        "width": final_w,
        "height": final_h,
        "caption": (caption or "").strip()[:280],
        "frame_style": safe_frame,
    }


def delete_stored_photo_files(storage_key: str | None, thumb_storage_key: str | None = None) -> None:
    backend = get_storage_backend()
    for key in (storage_key, thumb_storage_key):
        if key:
            try:
                backend.delete(key)
            except Exception:
                pass
