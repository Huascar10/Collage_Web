"""Servicios de negocio para Recuerdos, búsqueda, filtros, galería y sincronización offline."""
from __future__ import annotations

import random
from datetime import date, datetime, timezone
from flask import current_app
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import selectinload
from werkzeug.datastructures import FileStorage

from app.extensions import db
from app.models import Category, Favorite, Memory, MemoryPhoto, MemoryTag, Tag, User
from app.services.audit_service import log_activity
from app.services.media_service import MediaValidationError, delete_stored_photo_files, process_and_store_photo
from app.utils.dates import parse_iso_date
from app.utils.validation import parse_tags_input, slugify


class MemoryServiceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _sync_tags(memory: Memory, raw_tags: str | list[str] | None) -> None:
    tag_names = parse_tags_input(raw_tags)
    memory.tag_links.clear()
    db.session.flush()

    for name in tag_names:
        slug = slugify(name, max_len=50)
        tag = db.session.scalar(select(Tag).where(Tag.slug == slug))
        if tag is None:
            tag = Tag(name=name, slug=slug)
            db.session.add(tag)
            db.session.flush()
        memory.tag_links.append(MemoryTag(memory_id=memory.id, tag_id=tag.id))


def _attach_photos(
    memory: Memory,
    files: list[FileStorage],
    captions: list[str] | None = None,
    frame_style: str = "classic",
) -> list[MemoryPhoto]:
    valid_files = [f for f in (files or []) if f and f.filename]
    if not valid_files:
        return []

    max_photos = int(current_app.config.get("MAX_PHOTOS_PER_MEMORY", 10))
    existing_count = len(memory.visible_photos)
    if existing_count + len(valid_files) > max_photos:
        raise MemoryServiceError(f"Un recuerdo puede tener como máximo {max_photos} fotografías.")

    created_photos: list[MemoryPhoto] = []
    start_order = existing_count
    try:
        for idx, file_item in enumerate(valid_files):
            cap = captions[idx] if captions and idx < len(captions) else ""
            meta = process_and_store_photo(file_item, caption=cap, frame_style=frame_style)
            photo = MemoryPhoto(
                memory_id=memory.id,
                storage_key=meta["storage_key"],
                thumb_storage_key=meta["thumb_storage_key"],
                original_filename=meta["original_filename"],
                mime_type=meta["mime_type"],
                file_size=meta["file_size"],
                width=meta["width"],
                height=meta["height"],
                caption=meta["caption"],
                frame_style=meta["frame_style"],
                sort_order=start_order + idx,
            )
            db.session.add(photo)
            created_photos.append(photo)
    except MediaValidationError as exc:
        for p in created_photos:
            delete_stored_photo_files(p.storage_key, p.thumb_storage_key)
        raise MemoryServiceError(str(exc), status_code=400) from exc

    return created_photos


def create_memory(
    *,
    author: User,
    title: str,
    event_date_raw: str | date,
    description: str,
    why_keep: str = "",
    photo_note: str = "",
    category_id: int | str | None = None,
    tags_input: str | list[str] | None = None,
    status: str = "published",
    photo_files: list[FileStorage] | None = None,
    photo_captions: list[str] | None = None,
    frame_style: str = "classic",
    client_operation_id: str | None = None,
    is_demo: bool = False,
) -> tuple[Memory, bool]:
    """Crea un recuerdo nuevo. Devuelve `(memory, created_new)` con idempotencia para modo offline."""
    clean_op_id = (client_operation_id or "").strip()[:80] or None
    if clean_op_id:
        existing = db.session.scalar(select(Memory).where(Memory.client_operation_id == clean_op_id))
        if existing is not None:
            if existing.author_id != author.id and not author.is_admin:
                raise MemoryServiceError("Conflicto de identificador de operación.", status_code=409)
            return existing, False

    clean_title = (title or "").strip()
    if len(clean_title) < 2 or len(clean_title) > 160:
        raise MemoryServiceError("El título debe tener entre 2 y 160 caracteres.")

    if isinstance(event_date_raw, date):
        ev_date = event_date_raw
    else:
        ev_date = parse_iso_date(str(event_date_raw or ""))
    if ev_date is None:
        raise MemoryServiceError("Indica una fecha válida para el momento.")

    clean_desc = (description or "").strip()
    if len(clean_desc) < 3:
        raise MemoryServiceError("Cuéntanos un poco sobre este recuerdo en la descripción.")
    if len(clean_desc) > 6000:
        raise MemoryServiceError("La descripción supera el límite permitido (6000 caracteres).")

    clean_status = (status or "published").strip().lower()
    if clean_status not in ("published", "draft", "private"):
        clean_status = "published"

    cat_id: int | None = None
    if category_id not in (None, "", "0"):
        try:
            candidate = int(category_id)
            if db.session.get(Category, candidate):
                cat_id = candidate
        except (TypeError, ValueError):
            pass

    memory = Memory(
        author_id=author.id,
        category_id=cat_id,
        title=clean_title,
        event_date=ev_date,
        description=clean_desc,
        why_keep=(why_keep or "").strip()[:2000],
        photo_note=(photo_note or "").strip()[:300],
        status=clean_status,
        published_at=_utcnow() if clean_status == "published" else None,
        client_operation_id=clean_op_id,
        is_demo=bool(is_demo),
    )
    db.session.add(memory)
    db.session.flush()

    _sync_tags(memory, tags_input)
    _attach_photos(memory, photo_files or [], photo_captions, frame_style=frame_style)

    log_activity(
        action="memory.created",
        actor_id=author.id,
        entity_type="memory",
        entity_id=memory.id,
        details=f"Recuerdo '{memory.title}' guardado ({memory.status}).",
    )
    db.session.commit()
    return memory, True


def update_memory(
    memory: Memory,
    *,
    editor: User,
    title: str,
    event_date_raw: str | date,
    description: str,
    why_keep: str = "",
    photo_note: str = "",
    category_id: int | str | None = None,
    tags_input: str | list[str] | None = None,
    status: str = "published",
    photo_files: list[FileStorage] | None = None,
    photo_captions: list[str] | None = None,
    remove_photo_ids: list[int] | None = None,
    existing_photo_captions: dict[int, str] | None = None,
    frame_style: str = "classic",
    expected_updated_at: str | None = None,
) -> Memory:
    if memory.is_deleted or not memory.can_edit(editor):
        raise MemoryServiceError("No tienes permiso para editar este recuerdo.", status_code=403)

    # Control básico de conflictos para edición/sincronización
    if expected_updated_at and memory.updated_at:
        current_iso = memory.updated_at.isoformat()
        if expected_updated_at != current_iso:
            raise MemoryServiceError(
                "Este recuerdo fue modificado recientemente desde otro dispositivo. Recarga antes de guardar.",
                status_code=409,
            )

    clean_title = (title or "").strip()
    if len(clean_title) < 2 or len(clean_title) > 160:
        raise MemoryServiceError("El título debe tener entre 2 y 160 caracteres.")

    if isinstance(event_date_raw, date):
        ev_date = event_date_raw
    else:
        ev_date = parse_iso_date(str(event_date_raw or ""))
    if ev_date is None:
        raise MemoryServiceError("Indica una fecha válida.")

    clean_desc = (description or "").strip()
    if len(clean_desc) < 3 or len(clean_desc) > 6000:
        raise MemoryServiceError("La descripción debe tener entre 3 y 6000 caracteres.")

    clean_status = (status or memory.status).strip().lower()
    if clean_status not in ("published", "draft", "private"):
        clean_status = memory.status

    cat_id: int | None = None
    if category_id not in (None, "", "0"):
        try:
            candidate = int(category_id)
            if db.session.get(Category, candidate):
                cat_id = candidate
        except (TypeError, ValueError):
            pass

    memory.title = clean_title
    memory.event_date = ev_date
    memory.description = clean_desc
    memory.why_keep = (why_keep or "").strip()[:2000]
    memory.photo_note = (photo_note or "").strip()[:300]
    memory.category_id = cat_id
    if clean_status == "published" and memory.published_at is None:
        memory.published_at = _utcnow()
    memory.status = clean_status

    # Actualizar subtítulos o eliminar fotos existentes marcadas
    remove_set = set(remove_photo_ids or [])
    for photo in memory.visible_photos:
        if photo.id in remove_set:
            photo.is_deleted = True
            delete_stored_photo_files(photo.storage_key, photo.thumb_storage_key)
        elif existing_photo_captions and photo.id in existing_photo_captions:
            photo.caption = (existing_photo_captions[photo.id] or "").strip()[:280]

    _sync_tags(memory, tags_input)
    _attach_photos(memory, photo_files or [], photo_captions, frame_style=frame_style)

    action = "admin.memory_edited" if (editor.is_admin and editor.id != memory.author_id) else "memory.updated"
    log_activity(
        action=action,
        actor_id=editor.id,
        entity_type="memory",
        entity_id=memory.id,
        details=f"Recuerdo '{memory.title}' actualizado.",
    )
    db.session.commit()
    return memory


def delete_memory(memory: Memory, actor: User) -> None:
    if memory.is_deleted:
        return
    if not memory.can_edit(actor):
        raise MemoryServiceError("No tienes permiso para eliminar este recuerdo.", status_code=403)

    memory.is_deleted = True
    memory.deleted_at = _utcnow()

    action = "admin.memory_deleted" if (actor.is_admin and actor.id != memory.author_id) else "memory.deleted"
    log_activity(
        action=action,
        actor_id=actor.id,
        entity_type="memory",
        entity_id=memory.id,
        details=f"Recuerdo '{memory.title}' eliminado.",
    )
    db.session.commit()


def list_memories(
    *,
    current_user=None,
    search: str = "",
    author_id: int | None = None,
    category_slug: str = "",
    tag_slug: str = "",
    date_from: date | None = None,
    date_to: date | None = None,
    favorites_only: bool = False,
    favorite_scope: str = "personal",
    include_my_drafts: bool = False,
    page: int = 1,
    per_page: int = 9,
):
    stmt = (
        select(Memory)
        .options(
            selectinload(Memory.author),
            selectinload(Memory.category),
            selectinload(Memory.photos),
            selectinload(Memory.tag_links).selectinload(MemoryTag.tag),
            selectinload(Memory.comments),
            selectinload(Memory.favorites),
        )
        .where(Memory.is_deleted.is_(False))
    )

    is_auth = bool(current_user and getattr(current_user, "is_authenticated", False))
    if include_my_drafts and is_auth:
        if current_user.is_admin:
            stmt = stmt.where(Memory.status.in_(["published", "draft", "private"]))
        else:
            stmt = stmt.where(or_(Memory.status == "published", Memory.author_id == current_user.id))
    else:
        stmt = stmt.where(Memory.status == "published")

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Memory.title.ilike(pattern),
                Memory.description.ilike(pattern),
                Memory.why_keep.ilike(pattern),
            )
        )

    if author_id:
        stmt = stmt.where(Memory.author_id == author_id)

    if category_slug and category_slug.strip():
        stmt = stmt.join(Memory.category).where(Category.slug == category_slug.strip())

    if tag_slug and tag_slug.strip():
        stmt = stmt.join(Memory.tag_links).join(MemoryTag.tag).where(Tag.slug == tag_slug.strip())

    if date_from:
        stmt = stmt.where(Memory.event_date >= date_from)
    if date_to:
        stmt = stmt.where(Memory.event_date <= date_to)

    if favorites_only:
        if favorite_scope == "shared":
            stmt = stmt.join(Memory.favorites).where(Favorite.scope == "shared")
        elif is_auth:
            stmt = stmt.join(Memory.favorites).where(
                Favorite.user_id == current_user.id, Favorite.scope == "personal"
            )
        else:
            stmt = stmt.where(Memory.id == -1)

    stmt = stmt.distinct().order_by(desc(Memory.event_date), desc(Memory.created_at))

    # Conteo y paginación limpia compatible con SQLite y PostgreSQL
    all_ids_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.session.scalar(all_ids_stmt) or 0
    page = max(1, page)
    per_page = max(1, min(per_page, 50))
    items = db.session.scalars(stmt.offset((page - 1) * per_page).limit(per_page)).all()
    total_pages = max(1, (total + per_page - 1) // per_page)
    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_prev": page > 1,
        "has_next": page < total_pages,
    }


def get_random_published_memory(exclude_id: int | None = None) -> Memory | None:
    stmt = select(Memory.id).where(Memory.status == "published", Memory.is_deleted.is_(False))
    ids = list(db.session.scalars(stmt).all())
    if not ids:
        return None
    if exclude_id and len(ids) > 1 and exclude_id in ids:
        ids = [mid for mid in ids if mid != exclude_id]
    chosen_id = random.choice(ids)
    return db.session.scalar(
        select(Memory)
        .options(
            selectinload(Memory.author),
            selectinload(Memory.category),
            selectinload(Memory.photos),
            selectinload(Memory.tag_links).selectinload(MemoryTag.tag),
            selectinload(Memory.comments),
            selectinload(Memory.favorites),
        )
        .where(Memory.id == chosen_id)
    )


def list_gallery_photos(
    *,
    author_id: int | None = None,
    category_slug: str = "",
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = 1,
    per_page: int = 24,
) -> dict:
    stmt = (
        select(MemoryPhoto)
        .join(MemoryPhoto.memory)
        .options(
            selectinload(MemoryPhoto.memory).selectinload(Memory.author),
            selectinload(MemoryPhoto.memory).selectinload(Memory.category),
        )
        .where(
            MemoryPhoto.is_deleted.is_(False),
            Memory.is_deleted.is_(False),
            Memory.status == "published",
        )
    )

    if author_id:
        stmt = stmt.where(Memory.author_id == author_id)
    if category_slug and category_slug.strip():
        stmt = stmt.join(Memory.category).where(Category.slug == category_slug.strip())
    if date_from:
        stmt = stmt.where(Memory.event_date >= date_from)
    if date_to:
        stmt = stmt.where(Memory.event_date <= date_to)

    stmt = stmt.order_by(desc(Memory.event_date), desc(MemoryPhoto.created_at))
    total = db.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = max(1, page)
    per_page = max(1, min(per_page, 60))
    items = db.session.scalars(stmt.offset((page - 1) * per_page).limit(per_page)).all()
    total_pages = max(1, (total + per_page - 1) // per_page)
    return {
        "items": items,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages,
        "has_prev": page > 1,
        "has_next": page < total_pages,
    }



def get_ambient_background_photos(limit: int = 6) -> list[dict]:
    """Devuelve hasta `limit` miniaturas de fotografías EXCLUSIVAMENTE públicas y publicadas para la ambientación de fondo.

    Seguridad estricta:
    - Solo `Memory.status == 'published'` y `is_deleted == False` en recuerdo y fotografía.
    - Nunca expone borradores, recuerdos privados ni URLs directas nuevas; reutiliza `/media/photos/<id>?variant=thumb`.
    - Selección determinística (ordenada por fecha y ID) para estabilidad visual al pasar de página.
    """
    cap = max(1, min(limit, 8))
    stmt = (
        select(MemoryPhoto)
        .join(MemoryPhoto.memory)
        .options(selectinload(MemoryPhoto.memory))
        .where(
            MemoryPhoto.is_deleted.is_(False),
            Memory.is_deleted.is_(False),
            Memory.status == "published",
        )
        .order_by(desc(Memory.event_date), desc(MemoryPhoto.id))
        .limit(cap * 4)
    )
    candidates = list(db.session.scalars(stmt).all())
    if not candidates:
        return []

    selected: list[MemoryPhoto] = []
    seen_memory_ids: set[int] = set()
    leftovers: list[MemoryPhoto] = []
    for photo in candidates:
        if photo.memory_id not in seen_memory_ids and len(selected) < cap:
            selected.append(photo)
            seen_memory_ids.add(photo.memory_id)
        else:
            leftovers.append(photo)
    for photo in leftovers:
        if len(selected) >= cap:
            break
        selected.append(photo)

    selected.sort(key=lambda p: p.id)

    return [
        {
            "id": p.id,
            "memory_id": p.memory_id,
            "thumb_url": f"/media/photos/{p.id}?variant=thumb",
            "frame_style": p.frame_style or "classic",
            "width": p.width,
            "height": p.height,
        }
        for p in selected
    ]
