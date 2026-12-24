"""Rutas de creación, edición y eliminación de recuerdos, comentarios y favoritos."""
from datetime import date

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import asc, select

from app.auth import member_required
from app.extensions import db
from app.models import Category, Comment, Memory
from app.services import (
    MemoryServiceError,
    SocialServiceError,
    add_comment,
    create_memory,
    create_timeline_event,
    delete_comment,
    delete_memory,
    get_site_settings,
    list_favorites_for_view,
    toggle_favorite,
    update_memory,
)
from app.utils.opengraph import build_og_metadata

memories_bp = Blueprint("memories", __name__)


def _active_categories():
    return list(
        db.session.scalars(
            select(Category).where(Category.is_active.is_(True)).order_by(asc(Category.sort_order), asc(Category.name))
        ).all()
    )


@memories_bp.route("/recuerdos/nuevo", methods=["GET", "POST"])
@member_required
def create():
    categories = _active_categories()
    if request.method == "POST":
        action = request.form.get("submit_action", "publish")
        status = "draft" if action == "draft" else request.form.get("status", "published")
        photo_files = request.files.getlist("photos")
        photo_captions = request.form.getlist("photo_captions")
        frame_style = request.form.get("frame_style", "classic")
        add_to_timeline = request.form.get("add_to_timeline") == "on"

        try:
            memory, _ = create_memory(
                author=current_user,
                title=request.form.get("title", ""),
                event_date_raw=request.form.get("event_date", ""),
                description=request.form.get("description", ""),
                why_keep=request.form.get("why_keep", ""),
                photo_note=request.form.get("photo_note", ""),
                category_id=request.form.get("category_id"),
                tags_input=request.form.get("tags", ""),
                status=status,
                photo_files=photo_files,
                photo_captions=photo_captions,
                frame_style=frame_style,
                client_operation_id=request.form.get("client_operation_id"),
            )
            if add_to_timeline and memory.status == "published":
                create_timeline_event(
                    actor=current_user,
                    event_date_raw=memory.event_date,
                    title=memory.title,
                    summary=memory.why_keep or memory.description[:300],
                    chapter_label=memory.category.name if memory.category else "Hito",
                    memory_id=memory.id,
                    status="published",
                )
            if memory.status == "draft":
                flash("Recuerdo guardado como borrador en Mi Cuenta.", "info")
            else:
                flash("¡Recuerdo guardado en Nuestra Historia!", "success")
            return redirect(url_for("public.memory_detail", memory_id=memory.id))
        except MemoryServiceError as exc:
            flash(exc.message, "error")
            return (
                render_template(
                    "memories/form.html",
                    mode="create",
                    memory=None,
                    categories=categories,
                    form_data=request.form,
                    today_iso=date.today().isoformat(),
                ),
                exc.status_code,
            )

    return render_template(
        "memories/form.html",
        mode="create",
        memory=None,
        categories=categories,
        form_data={},
        today_iso=date.today().isoformat(),
    )


@memories_bp.route("/recuerdos/<int:memory_id>/editar", methods=["GET", "POST"])
@member_required
def edit(memory_id: int):
    memory = db.session.get(Memory, memory_id)
    if memory is None or memory.is_deleted:
        abort(404)
    if not memory.can_edit(current_user):
        abort(403)

    categories = _active_categories()
    if request.method == "POST":
        action = request.form.get("submit_action", "publish")
        status = "draft" if action == "draft" else request.form.get("status", memory.status)
        remove_ids = [int(v) for v in request.form.getlist("remove_photo_ids") if v.isdigit()]
        existing_captions = {}
        for photo in memory.visible_photos:
            key = f"existing_caption_{photo.id}"
            if key in request.form:
                existing_captions[photo.id] = request.form.get(key, "")

        try:
            update_memory(
                memory,
                editor=current_user,
                title=request.form.get("title", ""),
                event_date_raw=request.form.get("event_date", ""),
                description=request.form.get("description", ""),
                why_keep=request.form.get("why_keep", ""),
                photo_note=request.form.get("photo_note", ""),
                category_id=request.form.get("category_id"),
                tags_input=request.form.get("tags", ""),
                status=status,
                photo_files=request.files.getlist("photos"),
                photo_captions=request.form.getlist("photo_captions"),
                remove_photo_ids=remove_ids,
                existing_photo_captions=existing_captions,
                frame_style=request.form.get("frame_style", "classic"),
                expected_updated_at=request.form.get("expected_updated_at"),
            )
            flash("Cambios guardados en el recuerdo.", "success")
            return redirect(url_for("public.memory_detail", memory_id=memory.id))
        except MemoryServiceError as exc:
            flash(exc.message, "error")
            return (
                render_template(
                    "memories/form.html",
                    mode="edit",
                    memory=memory,
                    categories=categories,
                    form_data=request.form,
                    today_iso=date.today().isoformat(),
                ),
                exc.status_code,
            )

    return render_template(
        "memories/form.html",
        mode="edit",
        memory=memory,
        categories=categories,
        form_data={},
        today_iso=date.today().isoformat(),
    )


@memories_bp.route("/recuerdos/<int:memory_id>/eliminar", methods=["POST"])
@member_required
def delete(memory_id: int):
    memory = db.session.get(Memory, memory_id)
    if memory is None or memory.is_deleted:
        abort(404)
    if not memory.can_edit(current_user):
        abort(403)

    delete_memory(memory, current_user)
    flash("El recuerdo ha sido eliminado del álbum.", "info")
    return redirect(url_for("public.feed"))


@memories_bp.route("/recuerdos/<int:memory_id>/comentarios", methods=["POST"])
@member_required
def create_comment(memory_id: int):
    memory = db.session.get(Memory, memory_id)
    if memory is None or memory.is_deleted:
        abort(404)
    try:
        add_comment(memory, current_user, request.form.get("content", ""))
        flash("Comentario añadido al recuerdo.", "success")
    except SocialServiceError as exc:
        flash(exc.message, "error")
    return redirect(url_for("public.memory_detail", memory_id=memory.id) + "#comentarios")


@memories_bp.route("/comentarios/<int:comment_id>/eliminar", methods=["POST"])
@member_required
def remove_comment(comment_id: int):
    comment = db.session.get(Comment, comment_id)
    if comment is None or comment.is_deleted:
        abort(404)
    if not comment.can_modify(current_user):
        abort(403)

    memory_id = comment.memory_id
    delete_comment(comment, current_user)
    flash("Comentario eliminado.", "info")
    next_target = request.form.get("next")
    if next_target == "admin":
        return redirect(url_for("admin.comments"))
    return redirect(url_for("public.memory_detail", memory_id=memory_id) + "#comentarios")


@memories_bp.route("/favoritos")
def favorites():
    personal, shared = list_favorites_for_view(current_user)
    settings = get_site_settings()
    og = build_og_metadata(
        title=f"Favoritos — {settings['album_title']}",
        description="Los recuerdos favoritos e imprescindibles elegidos en nuestro álbum colaborativo.",
        path="/favoritos",
        site_settings=settings,
    )
    return render_template(
        "memories/favorites.html",
        personal_favorites=personal,
        shared_favorites=shared,
        og=og,
    )


@memories_bp.route("/recuerdos/<int:memory_id>/favorito", methods=["POST"])
@member_required
def favorite_toggle(memory_id: int):
    memory = db.session.get(Memory, memory_id)
    if memory is None or memory.is_deleted:
        abort(404)

    scope = request.form.get("scope") or (request.get_json(silent=True) or {}).get("scope") or "personal"
    try:
        marked = toggle_favorite(memory, current_user, scope=scope)
    except SocialServiceError as exc:
        if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify({"error": exc.message}), exc.status_code
        flash(exc.message, "error")
        return redirect(url_for("public.memory_detail", memory_id=memory.id))

    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"favorited": marked, "scope": "shared" if scope == "shared" else "personal"})

    label = "favoritos compartidos del grupo" if scope == "shared" else "tus favoritos personales"
    flash(
        f"Añadido a {label}." if marked else f"Quitado de {label}.",
        "success" if marked else "info",
    )
    return redirect(request.referrer or url_for("public.memory_detail", memory_id=memory.id))
