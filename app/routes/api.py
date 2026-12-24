"""API JSON v1 para PWA offline (IndexedDB + cola de sincronización), interactividad y futura APK Android (Capacitor)."""
from datetime import datetime, timezone

from flask import Blueprint, Response, current_app, jsonify, request
from flask_login import current_user
from sqlalchemy import text

from app.auth import member_required
from app.extensions import db
from app.models import Memory
from app.routes.public import build_public_url
from app.services import (
    MemoryServiceError,
    SocialServiceError,
    add_comment,
    create_memory,
    get_ambient_background_photos,
    get_random_published_memory,
    list_gallery_photos,
    list_memories,
    list_timeline_events,
    toggle_favorite,
    update_memory,
)
from app.utils.assets import get_available_music_tracks, get_available_sfx
from app.utils.qr import generate_qr_svg

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")


@api_bp.route("/health")
def health():
    db_ok = True
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    return (
        jsonify(
            {
                "status": "ok" if db_ok else "degraded",
                "database": "connected" if db_ok else "error",
                "storage_backend": current_app.config.get("STORAGE_BACKEND", "local"),
                "server_time": datetime.now(timezone.utc).isoformat(),
            }
        ),
        200 if db_ok else 503,
    )


@api_bp.route("/memories")
def api_list_memories():
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(50, max(1, request.args.get("per_page", 20, type=int)))
    result = list_memories(
        current_user=current_user,
        search=(request.args.get("q") or "").strip(),
        category_slug=(request.args.get("categoria") or "").strip(),
        tag_slug=(request.args.get("etiqueta") or "").strip(),
        page=page,
        per_page=per_page,
    )
    return jsonify(
        {
            "items": [m.to_dict(current_user=current_user, include_comments=True) for m in result["items"]],
            "total": result["total"],
            "page": result["page"],
            "total_pages": result["total_pages"],
            "synced_at": datetime.now(timezone.utc).isoformat(),
        }
    )


@api_bp.route("/memories/random")
def api_random_memory():
    exclude_id = request.args.get("prev", type=int)
    memory = get_random_published_memory(exclude_id=exclude_id)
    if memory is None:
        return jsonify({"memory": None}), 200
    return jsonify({"memory": memory.to_dict(current_user=current_user)})


@api_bp.route("/memories/sync", methods=["POST"])
@member_required
def api_sync_memory():
    """Crea o sincroniza un recuerdo desde la cola offline con idempotencia por client_operation_id."""
    if request.is_json:
        payload = request.get_json(silent=True) or {}
        photo_files = []
        photo_captions = []
    else:
        payload = request.form
        photo_files = request.files.getlist("photos")
        photo_captions = request.form.getlist("photo_captions")

    client_op_id = (payload.get("client_operation_id") or "").strip()
    if not client_op_id:
        return jsonify({"error": "Falta client_operation_id para garantizar sincronización sin duplicados."}), 400

    try:
        memory, created = create_memory(
            author=current_user,
            title=payload.get("title", ""),
            event_date_raw=payload.get("event_date", ""),
            description=payload.get("description", ""),
            why_keep=payload.get("why_keep", ""),
            photo_note=payload.get("photo_note", ""),
            category_id=payload.get("category_id"),
            tags_input=payload.get("tags", ""),
            status=payload.get("status", "published"),
            photo_files=photo_files,
            photo_captions=photo_captions,
            frame_style=payload.get("frame_style", "classic"),
            client_operation_id=client_op_id,
        )
    except MemoryServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    return (
        jsonify(
            {
                "status": "created" if created else "deduplicated",
                "deduplicated": not created,
                "memory": memory.to_dict(current_user=current_user),
            }
        ),
        201 if created else 200,
    )


@api_bp.route("/memories/<int:memory_id>", methods=["PATCH"])
@member_required
def api_update_memory(memory_id: int):
    memory = db.session.get(Memory, memory_id)
    if memory is None or memory.is_deleted:
        return jsonify({"error": "Recuerdo no encontrado."}), 404

    payload = request.get_json(silent=True) or {}
    try:
        updated = update_memory(
            memory,
            editor=current_user,
            title=payload.get("title", memory.title),
            event_date_raw=payload.get("event_date", memory.event_date),
            description=payload.get("description", memory.description),
            why_keep=payload.get("why_keep", memory.why_keep),
            photo_note=payload.get("photo_note", memory.photo_note),
            category_id=payload.get("category_id", memory.category_id),
            tags_input=payload.get("tags", [t.name for t in memory.tags]),
            status=payload.get("status", memory.status),
            expected_updated_at=payload.get("expected_updated_at"),
        )
    except MemoryServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    return jsonify({"memory": updated.to_dict(current_user=current_user)})


@api_bp.route("/memories/<int:memory_id>/favorite", methods=["POST"])
@member_required
def api_toggle_favorite(memory_id: int):
    memory = db.session.get(Memory, memory_id)
    if memory is None or memory.is_deleted:
        return jsonify({"error": "Recuerdo no encontrado."}), 404

    payload = request.get_json(silent=True) or {}
    scope = payload.get("scope", "personal")
    try:
        marked = toggle_favorite(memory, current_user, scope=scope)
    except SocialServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code
    return jsonify({"favorited": marked, "scope": "shared" if scope == "shared" else "personal"})


@api_bp.route("/memories/<int:memory_id>/comments", methods=["POST"])
@member_required
def api_add_comment(memory_id: int):
    memory = db.session.get(Memory, memory_id)
    if memory is None or memory.is_deleted:
        return jsonify({"error": "Recuerdo no encontrado."}), 404
    payload = request.get_json(silent=True) or {}
    try:
        comment = add_comment(memory, current_user, payload.get("content", ""))
    except SocialServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code
    return jsonify({"comment": comment.to_dict()}), 201


@api_bp.route("/timeline")
def api_timeline():
    events = list_timeline_events(order="asc", include_drafts=False)
    return jsonify(
        {
            "items": [e.to_dict() for e in events],
            "synced_at": datetime.now(timezone.utc).isoformat(),
        }
    )


@api_bp.route("/gallery")
def api_gallery():
    result = list_gallery_photos(page=1, per_page=60)
    return jsonify(
        {
            "items": [
                {
                    **p.to_dict(),
                    "memory_title": p.memory.title if p.memory else "",
                    "event_date": p.memory.event_date.isoformat() if (p.memory and p.memory.event_date) else None,
                    "author_name": p.memory.author.display_name if (p.memory and p.memory.author) else "",
                }
                for p in result["items"]
            ],
            "total": result["total"],
        }
    )


@api_bp.route("/ambient-photos")
def api_ambient_photos():
    """Devuelve únicamente miniaturas de recuerdos públicos publicados para actualizar la ambientación de fondo."""
    items = get_ambient_background_photos(limit=6)
    return jsonify({"items": items, "count": len(items)})


@api_bp.route("/music")
def api_music_tracks():
    tracks = get_available_music_tracks()
    return jsonify(
        {
            "available": bool(tracks),
            "tracks": tracks,
            "directories": ["Music/", "static/assets/music/"],
        }
    )


@api_bp.route("/sfx")
def api_sfx_status():
    effects = get_available_sfx()
    return jsonify(
        {
            "available": bool(effects),
            "effects": effects,
            "expected_directory": "static/assets/sfx/",
            "expected_names": ["page-flip.mp3", "camera-shutter.mp3", "letter-open.mp3"],
        }
    )


@api_bp.route("/qr.svg")
def api_qr_svg():
    path = (request.args.get("path") or "/").strip()
    if not path.startswith("/") or path.startswith("//"):
        path = "/"
    url = build_public_url(path)
    svg = generate_qr_svg(url)
    return Response(svg, mimetype="image/svg+xml", headers={"Cache-Control": "public, max-age=3600"})
