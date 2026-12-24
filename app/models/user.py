"""Modelo de usuario para las tres cuentas privadas de Nuestra Historia."""
from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="member", index=True)
    is_active_account = db.Column("is_active", db.Boolean, nullable=False, default=True, index=True)
    avatar_color = db.Column(db.String(16), nullable=False, default="#F7E4A1")
    bio = db.Column(db.String(280), nullable=False, default="")

    failed_login_attempts = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.DateTime(timezone=True), nullable=True)
    last_login_at = db.Column(db.DateTime(timezone=True), nullable=True)

    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    # Relaciones
    memories = db.relationship("Memory", back_populates="author", lazy="dynamic")
    comments = db.relationship(
        "Comment",
        foreign_keys="Comment.author_id",
        back_populates="author",
        lazy="dynamic",
    )
    favorites = db.relationship("Favorite", back_populates="user", lazy="dynamic", cascade="all, delete-orphan")
    activity_logs = db.relationship("ActivityLog", back_populates="actor", lazy="dynamic")

    __table_args__ = (
        db.CheckConstraint("role IN ('admin', 'member')", name="ck_users_role"),
    )

    @property
    def is_active(self) -> bool:
        """Flask-Login hook: impide acceso si la cuenta está desactivada."""
        return bool(self.is_active_account)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def initials(self) -> str:
        parts = [p for p in (self.display_name or self.username).strip().split() if p]
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return (parts[0][:2] if parts else "NH").upper()

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def is_locked(self) -> bool:
        if not self.locked_until:
            return False
        locked = self.locked_until
        if locked.tzinfo is None:
            locked = locked.replace(tzinfo=timezone.utc)
        return locked > utcnow()

    def to_public_dict(self) -> dict:
        return {
            "id": self.id,
            "username": self.username,
            "display_name": self.display_name,
            "avatar_color": self.avatar_color,
            "initials": self.initials,
            "role": self.role,
        }

    def __repr__(self) -> str:
        return f"<User {self.username} ({self.role})>"
