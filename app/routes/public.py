"""Rutas públicas y de consulta general: portada, muro, detalle, línea del tiempo, galería, sorpresa, QR, media y PWA."""
from io import BytesIO
from urllib.parse import urljoin

from flask import (
    Blueprint,
    abort,
    current_app,
    make_response,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)
from flask_login import current_user
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Category, Memory, MemoryPhoto, MemoryTag, Tag, TimelineEvent, User
from app.services import get_random_published_memory, list_gallery_photos, list_memories, list_timeline_events
from app.storage import get_storage_backend
from app.utils.assets import ALLOWED_AUDIO_EXTENSIONS, get_project_music_dir
from app.utils.dates import parse_iso_date
from app.utils.qr import generate_qr_svg

public_bp = Blueprint("public", __name__)


def build_public_url(path: str = "/") -> str:
    """Construye una URL absoluta respetando PUBLIC_BASE_URL (si está configurado) o request.url_root."""
    base = current_app.config.get("PUBLIC_BASE_URL") or request.url_root.rstrip("/")
    clean_path = path if path.startswith("/") else f"/{path}"
    return urljoin(base + "/", clean_path.lstrip("/"))


def _filter_metadata():
    authors = list(db.session.scalars(select(User).order_by(asc(User.display_name))).all())
    categories = list(
        db.session.scalars(
            select(Category).where(Category.is_active.is_(True)).order_by(asc(Category.sort_order), asc(Category.name))
        ).all()
    )
    tags = list(db.session.scalars(select(Tag).order_by(asc(Tag.name))).all())
    return authors, categories, tags


@public_bp.route("/")
def welcome():
    published_count = (
        db.session.query(Memory.id)
        .filter(Memory.status == "published", Memory.is_deleted.is_(False))
        .count()
    )
    photos_count = (
        db.session.query(MemoryPhoto.id)
        .join(MemoryPhoto.memory)
        .filter(MemoryPhoto.is_deleted.is_(False), Memory.status == "published", Memory.is_deleted.is_(False))
        .count()
    )
    latest_memories = list_memories(current_user=current_user, page=1, per_page=3)["items"]
    featured_photo = None
    for mem in latest_memories:
        if mem.visible_photos:
            featured_photo = mem.visible_photos[0]
            break

    return render_template(
        "public/welcome.html",
        published_count=published_count,
        photos_count=photos_count,
        latest_memories=latest_memories,
        featured_photo=featured_photo,
        og_url=build_public_url("/"),
        og_image=build_public_url("/static/assets/branding/cover-social.webp"),
    )


@public_bp.route("/recuerdos")
def feed():
    q = (request.args.get("q") or "").strip()
    author_raw = request.args.get("autor") or ""
    category_slug = (request.args.get("categoria") or "").strip()
    tag_slug = (request.args.get("etiqueta") or "").strip()
    date_from = parse_iso_date(request.args.get("desde"))
    date_to = parse_iso_date(request.args.get("hasta"))
    fav_filter = (request.args.get("favoritos") or "").strip().lower()
    page = max(1, request.args.get("page", 1, type=int))

    author_id = None
    if author_raw.isdigit():
        author_id = int(author_raw)

    favorites_only = fav_filter in ("1", "true", "personal", "shared")
    favorite_scope = "shared" if fav_filter == "shared" else "personal"

    result = list_memories(
        current_user=current_user,
        search=q,
        author_id=author_id,
        category_slug=category_slug,
        tag_slug=tag_slug,
        date_from=date_from,
        date_to=date_to,
        favorites_only=favorites_only,
        favorite_scope=favorite_scope,
        page=page,
        per_page=current_app.config.get("MEMORIES_PER_PAGE", 9),
    )

    authors, categories, tags = _filter_metadata()
    active_filters = any([q, author_id, category_slug, tag_slug, date_from, date_to, favorites_only])

    return render_template(
        "public/feed.html",
        memories=result["items"],
        pagination=result,
        authors=authors,
        categories=categories,
        tags=tags,
        filters={
            "q": q,
            "autor": author_id,
            "categoria": category_slug,
            "etiqueta": tag_slug,
            "desde": request.args.get("desde") or "",
            "hasta": request.args.get("hasta") or "",
            "favoritos": fav_filter,
        },
        active_filters=active_filters,
        og_url=build_public_url("/recuerdos"),
        og_image=build_public_url("/static/assets/branding/cover-social.webp"),
    )


@public_bp.route("/recuerdos/<int:memory_id>")
def memory_detail(memory_id: int):
    memory = db.session.scalar(
        select(Memory)
        .options(
            selectinload(Memory.author),
            selectinload(Memory.category),
            selectinload(Memory.photos),
            selectinload(Memory.tag_links).selectinload(MemoryTag.tag),
            selectinload(Memory.comments),
            selectinload(Memory.favorites),
        )
        .where(Memory.id == memory_id)
    )
    if memory is None or not memory.can_view(current_user):
        abort(404)

    uid = current_user.id if current_user.is_authenticated else None
    is_personal_fav = any(f.user_id == uid and f.scope == "personal" for f in memory.favorites) if uid else False
    is_shared_fav = any(f.user_id == uid and f.scope == "shared" for f in memory.favorites) if uid else False
    shared_fav_count = sum(1 for f in memory.favorites if f.scope == "shared")

    detail_path = url_for("public.memory_detail", memory_id=memory.id)
    og_image = (
        build_public_url(url_for("public.serve_photo", photo_id=memory.visible_photos[0].id))
        if (memory.is_publicly_visible and memory.visible_photos)
        else build_public_url("/static/assets/branding/cover-social.webp")
    )

    return render_template(
        "public/memory_detail.html",
        memory=memory,
        is_personal_fav=is_personal_fav,
        is_shared_fav=is_shared_fav,
        shared_fav_count=shared_fav_count,
        share_url=build_public_url(detail_path),
        share_path=detail_path,
        og_title=f"{memory.title} — Nuestra Historia",
        og_description=(memory.description[:155] + "…") if len(memory.description) > 155 else memory.description,
        og_url=build_public_url(detail_path),
        og_image=og_image,
    )


@public_bp.route("/historia")
def timeline():
    order = "desc" if request.args.get("orden") == "desc" else "asc"
    mode = request.args.get("vista", "hitos")
    events = list_timeline_events(order=order, include_drafts=False)

    # También construir secuencia cronológica de recuerdos publicados para enriquecer la línea del tiempo
    mem_stmt = (
        select(Memory)
        .options(selectinload(Memory.author), selectinload(Memory.photos), selectinload(Memory.category))
        .where(Memory.status == "published", Memory.is_deleted.is_(False))
    )
    mem_stmt = mem_stmt.order_by(desc(Memory.event_date) if order == "desc" else asc(Memory.event_date))
    chronological_memories = list(db.session.scalars(mem_stmt).all())

    # Si no hay hitos explícitos, mostrar los recuerdos publicados en orden cronológico para no dejar la línea vacía
    if not events and chronological_memories and mode == "hitos":
        effective_mode = "completo"
    else:
        effective_mode = mode if mode in ("hitos", "completo") else "hitos"

    entries = []
    if effective_mode == "hitos":
        for ev in events:
            entries.append(
                {
                    "kind": "event",
                    "id": ev.id,
                    "event_date": ev.event_date,
                    "year": ev.event_date.year,
                    "title": ev.title,
                    "summary": ev.summary,
                    "chapter_label": ev.chapter_label or "Capítulo",
                    "photo": ev.cover_photo,
                    "memory_id": ev.memory_id if (ev.memory and ev.memory.is_publicly_visible) else None,
                    "is_demo": ev.is_demo,
                }
            )
    else:
        seen_memory_ids = set()
        for ev in events:
            if ev.memory_id:
                seen_memory_ids.add(ev.memory_id)
            entries.append(
                {
                    "kind": "event",
                    "id": ev.id,
                    "event_date": ev.event_date,
                    "year": ev.event_date.year,
                    "title": ev.title,
                    "summary": ev.summary,
                    "chapter_label": ev.chapter_label or "Hito",
                    "photo": ev.cover_photo,
                    "memory_id": ev.memory_id if (ev.memory and ev.memory.is_publicly_visible) else None,
                    "is_demo": ev.is_demo,
                }
            )
        for mem in chronological_memories:
            if mem.id in seen_memory_ids:
                continue
            entries.append(
                {
                    "kind": "memory",
                    "id": mem.id,
                    "event_date": mem.event_date,
                    "year": mem.event_date.year,
                    "title": mem.title,
                    "summary": (mem.description[:220] + "…") if len(mem.description) > 220 else mem.description,
                    "chapter_label": mem.category.name if mem.category else "Recuerdo",
                    "photo": mem.visible_photos[0] if mem.visible_photos else None,
                    "memory_id": mem.id,
                    "is_demo": mem.is_demo,
                }
            )
        entries.sort(key=lambda item: item["event_date"], reverse=(order == "desc"))

    return render_template(
        "public/timeline.html",
        entries=entries,
        order=order,
        mode=effective_mode,
        has_explicit_events=bool(events),
        og_url=build_public_url("/historia"),
        og_image=build_public_url("/static/assets/branding/cover-social.webp"),
    )


@public_bp.route("/galeria")
def gallery():
    author_raw = request.args.get("autor") or ""
    author_id = int(author_raw) if author_raw.isdigit() else None
    category_slug = (request.args.get("categoria") or "").strip()
    date_from = parse_iso_date(request.args.get("desde"))
    date_to = parse_iso_date(request.args.get("hasta"))
    page = max(1, request.args.get("page", 1, type=int))

    result = list_gallery_photos(
        author_id=author_id,
        category_slug=category_slug,
        date_from=date_from,
        date_to=date_to,
        page=page,
        per_page=current_app.config.get("GALLERY_PER_PAGE", 24),
    )
    authors, categories, _ = _filter_metadata()
    return render_template(
        "public/gallery.html",
        photos=result["items"],
        pagination=result,
        authors=authors,
        categories=categories,
        filters={
            "autor": author_id,
            "categoria": category_slug,
            "desde": request.args.get("desde") or "",
            "hasta": request.args.get("hasta") or "",
        },
        og_url=build_public_url("/galeria"),
        og_image=build_public_url("/static/assets/branding/cover-social.webp"),
    )


@public_bp.route("/sorprendeme")
def surprise():
    exclude_id = request.args.get("prev", type=int)
    memory = get_random_published_memory(exclude_id=exclude_id)
    return render_template(
        "public/surprise.html",
        memory=memory,
        og_url=build_public_url("/sorprendeme"),
        og_image=build_public_url("/static/assets/branding/cover-social.webp"),
    )


@public_bp.route("/compartir")
def share_page():
    target_path = request.args.get("ruta", "/").strip()
    if not target_path.startswith("/") or target_path.startswith("//"):
        target_path = "/"
    share_url = build_public_url(target_path)
    qr_svg = generate_qr_svg(share_url)
    return render_template(
        "public/share.html",
        share_url=share_url,
        target_path=target_path,
        qr_svg=qr_svg,
        og_url=build_public_url("/compartir"),
        og_image=build_public_url("/static/assets/branding/cover-social.webp"),
    )


@public_bp.route("/media/photos/<int:photo_id>")
def serve_photo(photo_id: int):
    """Entrega controlada de fotografías verificando visibilidad del recuerdo asociado."""
    photo = db.session.scalar(
        select(MemoryPhoto).options(selectinload(MemoryPhoto.memory)).where(MemoryPhoto.id == photo_id)
    )
    if photo is None or photo.is_deleted or photo.memory is None:
        abort(404)
    if not photo.memory.can_view(current_user):
        abort(404)

    use_thumb = request.args.get("variant") == "thumb" and bool(photo.thumb_storage_key)
    storage_key = photo.thumb_storage_key if use_thumb else photo.storage_key
    mime_type = "image/webp" if use_thumb else photo.mime_type

    backend = get_storage_backend()
    try:
        data = backend.read_bytes(storage_key)
    except FileNotFoundError:
        if use_thumb:
            try:
                data = backend.read_bytes(photo.storage_key)
                mime_type = photo.mime_type
            except FileNotFoundError:
                abort(404)
        else:
            abort(404)

    response = make_response(send_file(BytesIO(data), mimetype=mime_type))
    if photo.memory.is_publicly_visible:
        response.headers["Cache-Control"] = "public, max-age=86400"
    else:
        response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@public_bp.route("/media/music/<path:filename>")
def serve_music(filename: str):
    """Entrega pistas de audio reales ubicadas en `Music/` con soporte Range (206) para reproducción fluida."""
    from pathlib import Path

    if ".." in Path(filename).parts or Path(filename).suffix.lower() not in ALLOWED_AUDIO_EXTENSIONS:
        abort(404)
    music_dir = get_project_music_dir()
    target = (music_dir / filename).resolve()
    if not music_dir.is_dir() or music_dir.resolve() not in target.parents or not target.is_file():
        abort(404)
    response = make_response(send_from_directory(str(music_dir.resolve()), filename, conditional=True))
    response.headers.setdefault("Cache-Control", "public, max-age=86400")
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@public_bp.route("/manifest.webmanifest")
def manifest():
    resp = make_response(send_from_directory(current_app.static_folder, "manifest.webmanifest"))
    resp.headers["Content-Type"] = "application/manifest+json; charset=utf-8"
    resp.headers["Cache-Control"] = "public, max-age=3600"
    return resp


@public_bp.route("/sw.js")
def service_worker():
    resp = make_response(send_from_directory(current_app.static_folder, "sw.js"))
    resp.headers["Content-Type"] = "application/javascript; charset=utf-8"
    resp.headers["Service-Worker-Allowed"] = "/"
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp


@public_bp.route("/offline")
def offline_page():
    return render_template("public/offline.html")


@public_bp.route("/favicon.ico")
def favicon():
    return send_from_directory(f"{current_app.static_folder}/pwa", "favicon.ico")
