"""Servicios para la Línea del Tiempo cronológica 'Nuestra Historia'."""
from datetime import date
from sqlalchemy import asc, desc, select
from sqlalchemy.orm import selectinload

from app.extensions import db
from app.models import Memory, TimelineEvent, User
from app.services.audit_service import log_activity
from app.utils.dates import parse_iso_date


class TimelineServiceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def list_timeline_events(order: str = "asc", include_drafts: bool = False) -> list[TimelineEvent]:
    stmt = (
        select(TimelineEvent)
        .options(selectinload(TimelineEvent.memory).selectinload(Memory.photos))
        .where(TimelineEvent.is_deleted.is_(False))
    )
    if not include_drafts:
        stmt = stmt.where(TimelineEvent.status == "published")

    if order == "desc":
        stmt = stmt.order_by(desc(TimelineEvent.event_date), desc(TimelineEvent.id))
    else:
        stmt = stmt.order_by(asc(TimelineEvent.event_date), asc(TimelineEvent.id))

    return list(db.session.scalars(stmt).all())


def create_timeline_event(
    *,
    actor: User,
    event_date_raw: str | date,
    title: str,
    summary: str = "",
    chapter_label: str = "",
    memory_id: int | str | None = None,
    is_milestone: bool = True,
    status: str = "published",
    is_demo: bool = False,
) -> TimelineEvent:
    clean_title = (title or "").strip()
    if len(clean_title) < 2 or len(clean_title) > 160:
        raise TimelineServiceError("El título del hito debe tener entre 2 y 160 caracteres.")

    ev_date = event_date_raw if isinstance(event_date_raw, date) else parse_iso_date(str(event_date_raw or ""))
    if ev_date is None:
        raise TimelineServiceError("Indica una fecha válida para el acontecimiento.")

    linked_memory_id: int | None = None
    if memory_id not in (None, "", "0"):
        try:
            cand = int(memory_id)
            mem = db.session.get(Memory, cand)
            if mem and not mem.is_deleted:
                linked_memory_id = mem.id
        except (TypeError, ValueError):
            pass

    clean_status = "draft" if status == "draft" else "published"
    event = TimelineEvent(
        memory_id=linked_memory_id,
        created_by_id=actor.id,
        event_date=ev_date,
        title=clean_title,
        summary=(summary or "").strip()[:450],
        chapter_label=(chapter_label or "").strip()[:60],
        is_milestone=bool(is_milestone),
        status=clean_status,
        is_demo=bool(is_demo),
    )
    db.session.add(event)
    db.session.flush()
    log_activity(
        action="timeline.created",
        actor_id=actor.id,
        entity_type="timeline_event",
        entity_id=event.id,
        details=f"Hito añadido a la línea del tiempo: '{event.title}'.",
    )
    db.session.commit()
    return event


def delete_timeline_event(event: TimelineEvent, actor: User) -> None:
    if event.is_deleted:
        return
    event.is_deleted = True
    log_activity(
        action="timeline.deleted",
        actor_id=actor.id,
        entity_type="timeline_event",
        entity_id=event.id,
        details=f"Hito eliminado de la línea del tiempo: '{event.title}'.",
    )
    db.session.commit()
