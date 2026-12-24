"""Modelos de interacción social: Comment y Favorite (personal y compartido)."""
from datetime import datetime, timezone

from app.extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(db.Integer, primary_key=True)
    memory_id = db.Column(db.Integer, db.ForeignKey("memories.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    content = db.Column(db.String(1000), nullable=False)
    is_deleted = db.Column(db.Boolean, nullable=False, default=False, index=True)
    deleted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    moderated_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_demo = db.Column(db.Boolean, nullable=False, default=False, index=True)

    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    memory = db.relationship("Memory", back_populates="comments")
    author = db.relationship("User", foreign_keys=[author_id], back_populates="comments")
    moderated_by = db.relationship("User", foreign_keys=[moderated_by_id])

    def can_modify(self, user) -> bool:
        if not user or not getattr(user, "is_authenticated", False):
            return False
        return bool(user.is_admin or user.id == self.author_id)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "memory_id": self.memory_id,
            "author": self.author.to_public_dict() if self.author else None,
            "content": self.content,
            "is_demo": self.is_demo,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self) -> str:
        return f"<Comment #{self.id} on Memory #{self.memory_id}>"


class Favorite(db.Model):
    """Favoritos personales ('personal') y colección compartida del grupo ('shared')."""

    __tablename__ = "favorites"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    memory_id = db.Column(db.Integer, db.ForeignKey("memories.id", ondelete="CASCADE"), nullable=False, index=True)
    scope = db.Column(db.String(20), nullable=False, default="personal", index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="favorites")
    memory = db.relationship("Memory", back_populates="favorites")

    __table_args__ = (
        db.CheckConstraint("scope IN ('personal', 'shared')", name="ck_favorites_scope"),
        db.UniqueConstraint("user_id", "memory_id", "scope", name="uq_favorites_user_memory_scope"),
    )

    def __repr__(self) -> str:
        return f"<Favorite user={self.user_id} memory={self.memory_id} scope={self.scope}>"
