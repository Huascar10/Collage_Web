"""Servicios para comentarios (con moderación) y favoritos personales y compartidos."""
from datetime import datetime, timezone
from sqlalchemy import desc, select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Comment, Favorite, Memory, MemoryTag, User
from app.services.audit_service import log_activity


class SocialServiceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def add_comment(memory: Memory, author: User, raw_content: str, is_demo: bool = False) -> Comment:
    if memory.is_deleted or not memory.can_view(author):
        raise SocialServiceError("No puedes comentar en este recuerdo.", status_code=403)

    content = (raw_content or "").strip()
    if not content:
        raise SocialServiceError("Escribe un mensaje antes de publicar tu comentario.")
    if len(content) > 1000:
        raise SocialServiceError("El comentario no puede superar los 1000 caracteres.")

    comment = Comment(
        memory_id=memory.id,
        author_id=author.id,
        content=content,
        is_demo=bool(is_demo),
    )
    db.session.add(comment)
    db.session.commit()
    return comment


def delete_comment(comment: Comment, actor: User) -> None:
    if comment.is_deleted:
        return
    if not comment.can_modify(actor):
        raise SocialServiceError("No tienes permiso para eliminar este comentario.", status_code=403)

    comment.is_deleted = True
    comment.deleted_at = datetime.now(timezone.utc)
    if actor.is_admin and actor.id != comment.author_id:
        comment.moderated_by_id = actor.id
        log_activity(
            action="admin.comment_moderated",
            actor_id=actor.id,
            entity_type="comment",
            entity_id=comment.id,
            details=f"Comentario #{comment.id} moderado/eliminado en recuerdo #{comment.memory_id}.",
        )
    db.session.commit()


def toggle_favorite(memory: Memory, user: User, scope: str = "personal") -> bool:
    """Alterna favorito personal o favorito compartido del grupo. Devuelve True si quedó marcado."""
    clean_scope = "shared" if scope == "shared" else "personal"
    if not memory.is_publicly_visible and not memory.can_view(user):
        raise SocialServiceError("No puedes marcar este recuerdo como favorito.", status_code=403)

    existing = db.session.scalar(
        select(Favorite).where(
            Favorite.user_id == user.id,
            Favorite.memory_id == memory.id,
            Favorite.scope == clean_scope,
        )
    )
    if existing is not None:
        db.session.delete(existing)
        db.session.commit()
        return False

    fav = Favorite(user_id=user.id, memory_id=memory.id, scope=clean_scope)
    db.session.add(fav)
    db.session.commit()
    return True


def list_favorites_for_view(user: User | None) -> tuple[list[Memory], list[Memory]]:
    """Devuelve `(personal_favorites, shared_favorites)` claramente separados."""
    base_options = [
        selectinload(Memory.author),
        selectinload(Memory.category),
        selectinload(Memory.photos),
        selectinload(Memory.tag_links).selectinload(MemoryTag.tag),
        selectinload(Memory.comments),
        selectinload(Memory.favorites),
    ]

    personal: list[Memory] = []
    if user and getattr(user, "is_authenticated", False):
        stmt_personal = (
            select(Memory)
            .join(Memory.favorites)
            .options(*base_options)
            .where(
                Favorite.user_id == user.id,
                Favorite.scope == "personal",
                Memory.is_deleted.is_(False),
                Memory.status == "published",
            )
            .order_by(desc(Favorite.created_at))
        )
        personal = list(db.session.scalars(stmt_personal).unique().all())

    stmt_shared = (
        select(Memory)
        .join(Memory.favorites)
        .options(*base_options)
        .where(
            Favorite.scope == "shared",
            Memory.is_deleted.is_(False),
            Memory.status == "published",
        )
        .order_by(desc(Memory.event_date))
    )
    shared = list(db.session.scalars(stmt_shared).unique().all())
    return personal, shared
