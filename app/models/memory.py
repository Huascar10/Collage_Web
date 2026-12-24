"""Modelos principales del álbum: Memory, MemoryPhoto, Category, Tag y MemoryTag."""
from datetime import datetime, timezone

from app.extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Category(db.Model):
    __tablename__ = "categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(60), unique=True, nullable=False)
    slug = db.Column(db.String(70), unique=True, nullable=False, index=True)
    description = db.Column(db.String(220), nullable=False, default="")
    accent_color = db.Column(db.String(16), nullable=False, default="#F7E4A1")
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    memories = db.relationship("Memory", back_populates="category", lazy="dynamic")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "accent_color": self.accent_color,
            "sort_order": self.sort_order,
        }

    def __repr__(self) -> str:
        return f"<Category {self.name}>"


class Tag(db.Model):
    __tablename__ = "tags"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    slug = db.Column(db.String(60), unique=True, nullable=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    memory_links = db.relationship("MemoryTag", back_populates="tag", cascade="all, delete-orphan")

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "slug": self.slug}

    def __repr__(self) -> str:
        return f"<Tag #{self.slug}>"


class MemoryTag(db.Model):
    __tablename__ = "memory_tags"

    memory_id = db.Column(db.Integer, db.ForeignKey("memories.id", ondelete="CASCADE"), primary_key=True)
    tag_id = db.Column(db.Integer, db.ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    memory = db.relationship("Memory", back_populates="tag_links")
    tag = db.relationship("Tag", back_populates="memory_links")


class Memory(db.Model):
    __tablename__ = "memories"

    id = db.Column(db.Integer, primary_key=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)

    title = db.Column(db.String(160), nullable=False)
    event_date = db.Column(db.Date, nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    why_keep = db.Column(db.Text, nullable=False, default="")
    photo_note = db.Column(db.String(300), nullable=False, default="")

    # Estado de publicación: 'published' | 'draft' | 'private'
    status = db.Column(db.String(20), nullable=False, default="published", index=True)
    is_deleted = db.Column(db.Boolean, nullable=False, default=False, index=True)
    deleted_at = db.Column(db.DateTime(timezone=True), nullable=True)

    # Identificador de idempotencia para sincronización offline sin duplicados
    client_operation_id = db.Column(db.String(80), unique=True, nullable=True, index=True)

    # Marca explícita para separar cualquier dato de demostración del contenido real
    is_demo = db.Column(db.Boolean, nullable=False, default=False, index=True)

    published_at = db.Column(db.DateTime(timezone=True), nullable=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    # Relaciones
    author = db.relationship("User", back_populates="memories")
    category = db.relationship("Category", back_populates="memories")
    photos = db.relationship(
        "MemoryPhoto",
        back_populates="memory",
        order_by="MemoryPhoto.sort_order.asc(), MemoryPhoto.id.asc()",
        cascade="all, delete-orphan",
    )
    tag_links = db.relationship("MemoryTag", back_populates="memory", cascade="all, delete-orphan")
    comments = db.relationship(
        "Comment",
        back_populates="memory",
        order_by="Comment.created_at.asc()",
        cascade="all, delete-orphan",
    )
    favorites = db.relationship("Favorite", back_populates="memory", cascade="all, delete-orphan")
    timeline_events = db.relationship("TimelineEvent", back_populates="memory", lazy="dynamic")

    __table_args__ = (
        db.CheckConstraint("status IN ('published', 'draft', 'private')", name="ck_memories_status"),
        db.Index("ix_memories_public_feed", "status", "is_deleted", "event_date", "created_at"),
    )

    @property
    def tags(self) -> list[Tag]:
        return [link.tag for link in self.tag_links if link.tag is not None]

    @property
    def visible_photos(self) -> list["MemoryPhoto"]:
        return [p for p in self.photos if not p.is_deleted]

    @property
    def visible_comments(self) -> list:
        return [c for c in self.comments if not c.is_deleted]

    @property
    def is_publicly_visible(self) -> bool:
        return self.status == "published" and not self.is_deleted

    def can_view(self, user) -> bool:
        if self.is_deleted:
            return False
        if self.status == "published":
            return True
        if user and getattr(user, "is_authenticated", False):
            return user.is_admin or user.id == self.author_id
        return False

    def can_edit(self, user) -> bool:
        if not user or not getattr(user, "is_authenticated", False):
            return False
        return bool(user.is_admin or user.id == self.author_id)

    def to_dict(self, current_user=None, include_comments: bool = False) -> dict:
        uid = current_user.id if (current_user and getattr(current_user, "is_authenticated", False)) else None
        personal_fav = any(f.user_id == uid and f.scope == "personal" for f in self.favorites) if uid else False
        shared_fav = any(f.scope == "shared" for f in self.favorites)
        data = {
            "id": self.id,
            "title": self.title,
            "event_date": self.event_date.isoformat() if self.event_date else None,
            "description": self.description,
            "why_keep": self.why_keep,
            "photo_note": self.photo_note,
            "status": self.status,
            "is_demo": self.is_demo,
            "client_operation_id": self.client_operation_id,
            "author": self.author.to_public_dict() if self.author else None,
            "category": self.category.to_dict() if self.category else None,
            "tags": [t.to_dict() for t in self.tags],
            "photos": [p.to_dict() for p in self.visible_photos],
            "comments_count": len(self.visible_comments),
            "is_personal_favorite": personal_fav,
            "is_shared_favorite": shared_fav,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_comments:
            data["comments"] = [c.to_dict() for c in self.visible_comments]
        return data

    def __repr__(self) -> str:
        return f"<Memory #{self.id} {self.title!r}>"


class MemoryPhoto(db.Model):
    __tablename__ = "memory_photos"

    id = db.Column(db.Integer, primary_key=True)
    memory_id = db.Column(db.Integer, db.ForeignKey("memories.id", ondelete="CASCADE"), nullable=False, index=True)
    storage_key = db.Column(db.String(255), nullable=False, unique=True)
    thumb_storage_key = db.Column(db.String(255), nullable=True)
    original_filename = db.Column(db.String(180), nullable=False, default="")
    mime_type = db.Column(db.String(64), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    width = db.Column(db.Integer, nullable=False)
    height = db.Column(db.Integer, nullable=False)
    caption = db.Column(db.String(280), nullable=False, default="")
    frame_style = db.Column(db.String(24), nullable=False, default="classic")
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    is_deleted = db.Column(db.Boolean, nullable=False, default=False, index=True)

    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    memory = db.relationship("Memory", back_populates="photos")

    @property
    def aspect_ratio(self) -> float:
        if self.height and self.height > 0:
            return round(self.width / self.height, 4)
        return 1.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "memory_id": self.memory_id,
            "url": f"/media/photos/{self.id}",
            "thumb_url": f"/media/photos/{self.id}?variant=thumb" if self.thumb_storage_key else f"/media/photos/{self.id}",
            "mime_type": self.mime_type,
            "file_size": self.file_size,
            "width": self.width,
            "height": self.height,
            "aspect_ratio": self.aspect_ratio,
            "caption": self.caption,
            "frame_style": self.frame_style,
            "sort_order": self.sort_order,
        }

    def __repr__(self) -> str:
        return f"<MemoryPhoto #{self.id} ({self.width}x{self.height})>"
