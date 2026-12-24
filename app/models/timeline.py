"""Modelo TimelineEvent para la sección cronológica 'Nuestra Historia'."""
from datetime import datetime, timezone

from app.extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimelineEvent(db.Model):
    __tablename__ = "timeline_events"

    id = db.Column(db.Integer, primary_key=True)
    memory_id = db.Column(db.Integer, db.ForeignKey("memories.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    event_date = db.Column(db.Date, nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    summary = db.Column(db.String(450), nullable=False, default="")
    chapter_label = db.Column(db.String(60), nullable=False, default="")
    is_milestone = db.Column(db.Boolean, nullable=False, default=True)
    status = db.Column(db.String(20), nullable=False, default="published", index=True)
    is_deleted = db.Column(db.Boolean, nullable=False, default=False, index=True)
    is_demo = db.Column(db.Boolean, nullable=False, default=False, index=True)

    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    memory = db.relationship("Memory", back_populates="timeline_events")
    created_by = db.relationship("User")

    __table_args__ = (
        db.CheckConstraint("status IN ('published', 'draft')", name="ck_timeline_status"),
    )

    @property
    def cover_photo(self):
        if self.memory and self.memory.is_publicly_visible and self.memory.visible_photos:
            return self.memory.visible_photos[0]
        return None

    def to_dict(self) -> dict:
        photo = self.cover_photo
        return {
            "id": self.id,
            "event_date": self.event_date.isoformat() if self.event_date else None,
            "title": self.title,
            "summary": self.summary,
            "chapter_label": self.chapter_label,
            "is_milestone": self.is_milestone,
            "is_demo": self.is_demo,
            "memory_id": self.memory_id if (self.memory and self.memory.is_publicly_visible) else None,
            "photo": photo.to_dict() if photo else None,
        }

    def __repr__(self) -> str:
        return f"<TimelineEvent #{self.id} {self.event_date} {self.title!r}>"
