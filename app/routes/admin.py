"""Panel exclusivo del administrador principal (gestión de cuentas, categorías, moderación, línea del tiempo y ajustes)."""
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import selectinload

from app.auth import admin_required
from app.extensions import db
from app.models import ActivityLog, Category, Comment, Memory, MemoryPhoto, TimelineEvent, User
from app.services import (
    AuthError,
    TimelineServiceError,
    create_timeline_event,
    create_user,
    delete_timeline_event,
    get_site_settings,
    log_activity,
    reset_user_password,
    toggle_user_active,
    update_site_settings,
    update_user_by_admin,
)
from app.utils.assets import get_asset_availability, get_available_music_tracks
from app.utils.validation import sanitize_hex_color, slugify

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@admin_required
def dashboard():
    stats = {
        "users_total": db.session.query(User.id).count(),
        "users_active": db.session.query(User.id).filter(User.is_active_account.is_(True)).count(),
        "memories_published": db.session.query(Memory.id)
        .filter(Memory.status == "published", Memory.is_deleted.is_(False))
        .count(),
        "memories_drafts": db.session.query(Memory.id)
        .filter(Memory.status.in_(["draft", "private"]), Memory.is_deleted.is_(False))
        .count(),
        "photos_total": db.session.query(MemoryPhoto.id).filter(MemoryPhoto.is_deleted.is_(False)).count(),
        "comments_total": db.session.query(Comment.id).filter(Comment.is_deleted.is_(False)).count(),
        "timeline_total": db.session.query(TimelineEvent.id).filter(TimelineEvent.is_deleted.is_(False)).count(),
        "demo_memories": db.session.query(Memory.id)
        .filter(Memory.is_demo.is_(True), Memory.is_deleted.is_(False))
        .count(),
    }
    recent_logs = list(
        db.session.scalars(
            select(ActivityLog).options(selectinload(ActivityLog.actor)).order_by(desc(ActivityLog.created_at)).limit(10)
        ).all()
    )
    assets_map = get_asset_availability()
    pending_assets_count = sum(1 for available in assets_map.values() if not available)
    music_tracks = get_available_music_tracks()

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_logs=recent_logs,
        storage_backend=current_app.config.get("STORAGE_BACKEND", "local"),
        pending_assets_count=pending_assets_count,
        music_tracks_count=len(music_tracks),
    )


@admin_bp.route("/usuarios", methods=["GET", "POST"])
@admin_required
def users():
    if request.method == "POST":
        action = request.form.get("action", "")
        try:
            if action == "create":
                create_user(
                    username=request.form.get("username", ""),
                    display_name=request.form.get("display_name", ""),
                    email=request.form.get("email", ""),
                    password=request.form.get("password", ""),
                    role="member",
                    avatar_color=request.form.get("avatar_color", "#F7E4A1"),
                    bio=request.form.get("bio", ""),
                    actor_id=current_user.id,
                )
                flash("Cuenta de miembro creada correctamente.", "success")
            elif action == "edit":
                target = db.session.get(User, request.form.get("user_id", type=int))
                if not target:
                    abort(404)
                update_user_by_admin(
                    target,
                    username=request.form.get("username", ""),
                    display_name=request.form.get("display_name", ""),
                    email=request.form.get("email", ""),
                    avatar_color=request.form.get("avatar_color", target.avatar_color),
                    bio=request.form.get("bio", ""),
                    actor_id=current_user.id,
                )
                flash(f"Cuenta '{target.username}' actualizada.", "success")
            elif action == "toggle_active":
                target = db.session.get(User, request.form.get("user_id", type=int))
                if not target:
                    abort(404)
                new_state = request.form.get("active") == "1"
                toggle_user_active(target, new_state, actor_id=current_user.id)
                flash(
                    f"Cuenta '{target.username}' {'reactivada' if new_state else 'desactivada'}.",
                    "info",
                )
            elif action == "reset_password":
                target = db.session.get(User, request.form.get("user_id", type=int))
                if not target:
                    abort(404)
                reset_user_password(target, request.form.get("new_password", ""), actor_id=current_user.id)
                flash(f"Contraseña restablecida para '{target.username}'.", "success")
        except AuthError as exc:
            flash(exc.message, "error")
        return redirect(url_for("admin.users"))

    all_users = list(db.session.scalars(select(User).order_by(asc(User.id))).all())
    max_accounts = int(current_app.config.get("MAX_PRIVATE_ACCOUNTS", 3))
    return render_template("admin/users.html", users=all_users, max_accounts=max_accounts)


@admin_bp.route("/categorias", methods=["GET", "POST"])
@admin_required
def categories():
    if request.method == "POST":
        action = request.form.get("action", "")
        if action == "create":
            name = (request.form.get("name") or "").strip()
            if len(name) < 2 or len(name) > 60:
                flash("El nombre de la categoría debe tener entre 2 y 60 caracteres.", "error")
            else:
                slug = slugify(name, max_len=65)
                if db.session.scalar(select(Category).where((Category.slug == slug) | (Category.name == name))):
                    flash("Ya existe una categoría con ese nombre.", "error")
                else:
                    cat = Category(
                        name=name,
                        slug=slug,
                        description=(request.form.get("description") or "").strip()[:220],
                        accent_color=sanitize_hex_color(request.form.get("accent_color"), "#F7E4A1"),
                        sort_order=request.form.get("sort_order", 10, type=int),
                        is_active=True,
                    )
                    db.session.add(cat)
                    db.session.flush()
                    log_activity(
                        action="admin.category_created",
                        actor_id=current_user.id,
                        entity_type="category",
                        entity_id=cat.id,
                        details=f"Categoría creada: '{cat.name}'.",
                    )
                    db.session.commit()
                    flash(f"Categoría '{cat.name}' creada.", "success")
        elif action == "edit":
            cat = db.session.get(Category, request.form.get("category_id", type=int))
            if not cat:
                abort(404)
            name = (request.form.get("name") or "").strip()
            if len(name) < 2 or len(name) > 60:
                flash("Nombre de categoría inválido.", "error")
            else:
                cat.name = name
                cat.description = (request.form.get("description") or "").strip()[:220]
                cat.accent_color = sanitize_hex_color(request.form.get("accent_color"), cat.accent_color)
                cat.sort_order = request.form.get("sort_order", cat.sort_order, type=int)
                log_activity(
                    action="admin.category_updated",
                    actor_id=current_user.id,
                    entity_type="category",
                    entity_id=cat.id,
                    details=f"Categoría actualizada: '{cat.name}'.",
                )
                db.session.commit()
                flash("Categoría actualizada.", "success")
        elif action == "toggle":
            cat = db.session.get(Category, request.form.get("category_id", type=int))
            if not cat:
                abort(404)
            cat.is_active = not cat.is_active
            log_activity(
                action="admin.category_toggled",
                actor_id=current_user.id,
                entity_type="category",
                entity_id=cat.id,
                details=f"Categoría '{cat.name}' {'activada' if cat.is_active else 'desactivada'}.",
            )
            db.session.commit()
            flash("Estado de categoría actualizado.", "info")
        return redirect(url_for("admin.categories"))

    all_categories = list(
        db.session.scalars(select(Category).order_by(asc(Category.sort_order), asc(Category.name))).all()
    )
    return render_template("admin/categories.html", categories=all_categories)


@admin_bp.route("/comentarios")
@admin_required
def comments():
    all_comments = list(
        db.session.scalars(
            select(Comment)
            .options(selectinload(Comment.author), selectinload(Comment.memory))
            .where(Comment.is_deleted.is_(False))
            .order_by(desc(Comment.created_at))
            .limit(100)
        ).all()
    )
    return render_template("admin/comments.html", comments=all_comments)


@admin_bp.route("/historia", methods=["GET", "POST"])
@admin_required
def timeline():
    if request.method == "POST":
        action = request.form.get("action", "create")
        try:
            if action == "create":
                create_timeline_event(
                    actor=current_user,
                    event_date_raw=request.form.get("event_date", ""),
                    title=request.form.get("title", ""),
                    summary=request.form.get("summary", ""),
                    chapter_label=request.form.get("chapter_label", ""),
                    memory_id=request.form.get("memory_id"),
                    status=request.form.get("status", "published"),
                )
                flash("Hito añadido a la línea del tiempo.", "success")
            elif action == "delete":
                ev = db.session.get(TimelineEvent, request.form.get("event_id", type=int))
                if not ev:
                    abort(404)
                delete_timeline_event(ev, current_user)
                flash("Hito eliminado de la línea del tiempo.", "info")
        except TimelineServiceError as exc:
            flash(exc.message, "error")
        return redirect(url_for("admin.timeline"))

    events = list(
        db.session.scalars(
            select(TimelineEvent)
            .options(selectinload(TimelineEvent.memory))
            .where(TimelineEvent.is_deleted.is_(False))
            .order_by(asc(TimelineEvent.event_date))
        ).all()
    )
    published_memories = list(
        db.session.scalars(
            select(Memory)
            .where(Memory.status == "published", Memory.is_deleted.is_(False))
            .order_by(desc(Memory.event_date))
            .limit(100)
        ).all()
    )
    return render_template("admin/timeline.html", events=events, published_memories=published_memories)


@admin_bp.route("/actividad")
@admin_required
def activity():
    logs = list(
        db.session.scalars(
            select(ActivityLog)
            .options(selectinload(ActivityLog.actor))
            .order_by(desc(ActivityLog.created_at))
            .limit(150)
        ).all()
    )
    return render_template("admin/activity.html", logs=logs)


@admin_bp.route("/ajustes", methods=["GET", "POST"])
@admin_required
def settings():
    if request.method == "POST":
        action = request.form.get("action", "save_settings")
        if action == "clear_demo":
            demo_memories = db.session.scalars(select(Memory).where(Memory.is_demo.is_(True))).all()
            demo_events = db.session.scalars(select(TimelineEvent).where(TimelineEvent.is_demo.is_(True))).all()
            demo_comments = db.session.scalars(select(Comment).where(Comment.is_demo.is_(True))).all()
            for item in demo_comments:
                db.session.delete(item)
            for item in demo_events:
                db.session.delete(item)
            for item in demo_memories:
                db.session.delete(item)
            log_activity(
                action="admin.demo_cleared",
                actor_id=current_user.id,
                entity_type="system",
                details=f"Datos de demostración eliminados ({len(demo_memories)} recuerdos, {len(demo_events)} hitos).",
            )
            db.session.commit()
            flash("Todos los datos de demostración han sido eliminados limpiamente.", "success")
            return redirect(url_for("admin.settings"))

        update_site_settings(
            {
                "album_title": request.form.get("album_title", ""),
                "album_subtitle": request.form.get("album_subtitle", ""),
                "welcome_note": request.form.get("welcome_note", ""),
                "public_notice": request.form.get("public_notice", ""),
                "featured_cover_caption": request.form.get("featured_cover_caption", ""),
            },
            actor_id=current_user.id,
        )
        flash("Ajustes generales guardados.", "success")
        return redirect(url_for("admin.settings"))

    demo_count = db.session.query(Memory.id).filter(Memory.is_demo.is_(True)).count()
    return render_template("admin/settings.html", settings=get_site_settings(), demo_count=demo_count)
