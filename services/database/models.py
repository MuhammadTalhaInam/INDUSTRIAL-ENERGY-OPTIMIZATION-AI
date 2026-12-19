"""PostgreSQL schema models.

Original operational event payloads are preserved as JSONB.
Indexed columns support querying without discarding legacy fields.
"""

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from services.database.base import Base


# Generic JSON type with native PostgreSQL JSONB storage.
JSON_DOCUMENT = JSON().with_variant(JSONB(), "postgresql")


def new_id():
    return str(uuid4())


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=new_id
    )
    issuer: Mapped[str] = mapped_column(String(500), nullable=False)
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    email: Mapped[str | None] = mapped_column(String(320))
    display_name: Mapped[str | None] = mapped_column(String(200))
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint("issuer", "subject", name="uq_users_issuer_subject"),
        Index("ix_users_email", "email"),
    )


class Role(Base):
    __tablename__ = "roles"

    role_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=new_id
    )
    role_name: Mapped[str] = mapped_column(
        String(40), nullable=False, unique=True
    )
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class UserRole(Base):
    __tablename__ = "user_roles"

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.user_id", ondelete="CASCADE"),
        primary_key=True
    )
    role_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("roles.role_id", ondelete="RESTRICT"),
        primary_key=True
    )
    assigned_by_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.user_id", ondelete="SET NULL")
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class OperationalEvent(Base):
    __tablename__ = "events"

    # Existing UUID string is retained; migration will not regenerate IDs.
    event_id: Mapped[str] = mapped_column(String(36), primary_key=True)

    fingerprint: Mapped[str] = mapped_column(
        String(128), nullable=False, unique=True
    )

    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="NEW", server_default="NEW"
    )

    severity: Mapped[str | None] = mapped_column(String(30))
    source_mode: Mapped[str | None] = mapped_column(String(80))

    is_live: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    is_simulated: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    # Complete original event dictionary, including fields not indexed here.
    event_data: Mapped[dict] = mapped_column(
        JSON_DOCUMENT, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('NEW', 'ACKNOWLEDGED', 'RESOLVED')",
            name="ck_events_valid_status"
        ),
        Index("ix_events_status_created", "status", "created_at"),
        Index("ix_events_source_mode", "source_mode"),
    )


class EventHistory(Base):
    __tablename__ = "event_history"

    history_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=new_id
    )

    event_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("events.event_id", ondelete="CASCADE"),
        nullable=False
    )

    action: Mapped[str] = mapped_column(String(40), nullable=False)

    # Legacy actor text is retained even if no authenticated user mapping exists.
    actor_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.user_id", ondelete="SET NULL")
    )
    actor_label: Mapped[str | None] = mapped_column(String(200))
    note: Mapped[str | None] = mapped_column(Text)

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    # Preserve the complete original history entry.
    history_data: Mapped[dict] = mapped_column(
        JSON_DOCUMENT, nullable=False
    )

    __table_args__ = (
        Index("ix_event_history_event_time", "event_id", "occurred_at"),
    )


class SystemAuditLog(Base):
    __tablename__ = "system_audit_log"

    audit_id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=new_id
    )

    actor_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.user_id", ondelete="SET NULL")
    )
    actor_label: Mapped[str | None] = mapped_column(String(200))

    action: Mapped[str] = mapped_column(String(100), nullable=False)
    resource_type: Mapped[str | None] = mapped_column(String(100))
    resource_id: Mapped[str | None] = mapped_column(String(200))

    details: Mapped[dict] = mapped_column(
        JSON_DOCUMENT, nullable=False, default=dict
    )

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        Index("ix_audit_actor_time", "actor_user_id", "occurred_at"),
        Index("ix_audit_resource", "resource_type", "resource_id"),
    )


class SchemaMigration(Base):
    __tablename__ = "schema_migrations"

    revision: Mapped[str] = mapped_column(String(100), primary_key=True)
    applied_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    description: Mapped[str | None] = mapped_column(Text)
