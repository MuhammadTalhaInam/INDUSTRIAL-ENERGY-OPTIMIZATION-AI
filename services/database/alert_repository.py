"""Transactional SQLAlchemy repository for operational events.

This repository is intentionally independent of the existing JSON
AlertManager until PostgreSQL integration has passed its regression gates.
"""

from copy import deepcopy
from datetime import datetime, timezone

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError

from services.alert_management import (
    AlertManager,
    VALID_STATUSES,
    VALID_SEVERITIES,
    _normalise_severity,
    _first,
    utc_now,
)

from services.database.models import (
    OperationalEvent,
    EventHistory,
)


def _parse_timestamp(value):
    """Convert legacy ISO timestamp strings into timezone-aware datetimes."""

    if isinstance(value, datetime):
        result = value
    elif value is None:
        result = datetime.now(timezone.utc)
    else:
        text = str(value).strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        try:
            result = datetime.fromisoformat(text)
        except ValueError:
            result = datetime.now(timezone.utc)

    if result.tzinfo is None:
        result = result.replace(tzinfo=timezone.utc)

    return result


def _event_to_dict(row):
    """Return a detached legacy-compatible event dictionary."""

    return deepcopy(row.event_data)


def _history_row(event_id, entry):
    return EventHistory(
        event_id=event_id,
        action=str(entry.get("action", "UNKNOWN")),
        actor_label=str(entry.get("actor", "UNKNOWN")),
        note=str(entry.get("note", "")),
        occurred_at=_parse_timestamp(entry.get("at")),
        history_data=deepcopy(entry),
    )


class PostgresAlertRepository:
    """Persistence repository preserving the legacy AlertManager contract."""

    def __init__(self, session_factory):
        if not callable(session_factory):
            raise TypeError("session_factory must be callable")
        self.session_factory = session_factory

    @staticmethod
    def _fingerprint(alert, source_mode):
        return AlertManager._fingerprint(alert, source_mode)

    def ingest_alerts(self, alerts, snapshot=None):
        if not isinstance(alerts, (list, tuple)):
            raise TypeError("alerts must be a list or tuple")

        snapshot = snapshot or {}
        if not isinstance(snapshot, dict):
            raise TypeError("snapshot must be a dictionary")

        created = []
        suppressed = []

        with self.session_factory.begin() as session:
            for alert in alerts:
                if not isinstance(alert, dict):
                    raise TypeError("Every alert must be a dictionary")

                source_mode = str(
                    _first(
                        alert,
                        ("source_mode",),
                        snapshot.get("source_mode", "UNSPECIFIED_SOURCE"),
                    )
                )

                fingerprint = self._fingerprint(alert, source_mode)

                existing = session.scalar(
                    select(OperationalEvent).where(
                        OperationalEvent.fingerprint == fingerprint
                    )
                )

                if existing is not None:
                    suppressed.append(existing.event_id)
                    continue

                created_at = utc_now()
                event_id = str(__import__("uuid").uuid4())

                severity = _normalise_severity(
                    _first(alert, ("severity", "priority", "level"), "INFO")
                )

                event = {
                    "event_id": event_id,
                    "fingerprint": fingerprint,
                    "alert_code": str(
                        _first(
                            alert,
                            ("alert_code", "code", "rule_id", "type"),
                            "UNCLASSIFIED",
                        )
                    ),
                    "title": str(
                        _first(
                            alert, ("title", "name", "message"),
                            "Operational advisory",
                        )
                    ),
                    "severity": severity,
                    "status": "NEW",
                    "metric": str(
                        _first(
                            alert, ("metric", "metric_name", "parameter"),
                            "UNKNOWN",
                        )
                    ),
                    "evidence": str(
                        _first(
                            alert, ("evidence", "message", "description"),
                            "No evidence supplied",
                        )
                    ),
                    "recommendation": str(
                        _first(
                            alert,
                            ("recommendation", "recommended_action", "action"),
                            "Review the observation.",
                        )
                    ),
                    "observed_at": str(
                        _first(
                            alert,
                            ("observed_at", "timestamp", "event_time"),
                            snapshot.get("timestamp", created_at),
                        )
                    ),
                    "created_at": created_at,
                    "acknowledged_at": None,
                    "acknowledged_by": None,
                    "resolved_at": None,
                    "resolved_by": None,
                    "resolution_note": None,
                    "source_mode": source_mode,
                    "is_simulated": bool(
                        alert.get(
                            "is_simulated",
                            snapshot.get("is_simulated", False),
                        )
                    ),
                    "is_live": bool(
                        alert.get(
                            "is_live",
                            snapshot.get("is_live", False),
                        )
                    ),
                    "history": [{
                        "action": "CREATED",
                        "at": created_at,
                        "actor": "SYSTEM",
                        "note": "Alert ingested into event manager.",
                    }],
                }

                row = OperationalEvent(
                    event_id=event_id,
                    fingerprint=fingerprint,
                    status="NEW",
                    severity=severity,
                    source_mode=source_mode,
                    is_live=event["is_live"],
                    is_simulated=event["is_simulated"],
                    event_data=deepcopy(event),
                    created_at=_parse_timestamp(created_at),
                )

                # Savepoint isolates a concurrent unique-fingerprint conflict.
                try:
                    with session.begin_nested():
                        session.add(row)
                        session.flush()
                        session.add(
                            _history_row(event_id, event["history"][0])
                        )

                    created.append(event_id)

                except IntegrityError:
                    # Another transaction may have inserted this fingerprint.
                    existing_id = session.scalar(
                        select(OperationalEvent.event_id).where(
                            OperationalEvent.fingerprint == fingerprint
                        )
                    )
                    if existing_id is None:
                        raise
                    suppressed.append(existing_id)

        return {
            "created_count": len(created),
            "suppressed_count": len(suppressed),
            "created_event_ids": created,
            "suppressed_event_ids": suppressed,
        }

    def get_event(self, event_id):
        with self.session_factory() as session:
            row = session.get(OperationalEvent, str(event_id))
            if row is None:
                raise KeyError(f"Event not found: {event_id}")
            return _event_to_dict(row)

    def list_events(self, status=None, severity=None, limit=None):
        if status:
            status = status.upper()
            if status not in VALID_STATUSES:
                raise ValueError(f"Invalid status: {status}")

        if severity:
            severity = _normalise_severity(severity)

        if limit is not None and limit < 0:
            raise ValueError("limit cannot be negative")

        with self.session_factory() as session:
            statement = select(OperationalEvent)

            if status:
                statement = statement.where(
                    OperationalEvent.status == status
                )

            if severity:
                statement = statement.where(
                    OperationalEvent.severity == severity
                )

            statement = statement.order_by(
                OperationalEvent.created_at.desc()
            )

            if limit is not None:
                statement = statement.limit(limit)

            rows = session.scalars(statement).all()
            return [_event_to_dict(row) for row in rows]

    def acknowledge(self, event_id, actor="OPERATOR", note=""):
        with self.session_factory.begin() as session:
            row = session.scalar(
                select(OperationalEvent)
                .where(OperationalEvent.event_id == str(event_id))
                .with_for_update()
            )

            if row is None:
                raise KeyError(f"Event not found: {event_id}")

            event = deepcopy(row.event_data)

            if event["status"] == "RESOLVED":
                raise ValueError("Resolved events cannot be acknowledged")

            if event["status"] == "ACKNOWLEDGED":
                return event

            now = utc_now()

            event["status"] = "ACKNOWLEDGED"
            event["acknowledged_at"] = now
            event["acknowledged_by"] = str(actor)

            entry = {
                "action": "ACKNOWLEDGED",
                "at": now,
                "actor": str(actor),
                "note": str(note),
            }

            event["history"].append(entry)

            row.status = "ACKNOWLEDGED"
            row.event_data = deepcopy(event)
            session.add(_history_row(event_id, entry))

            return deepcopy(event)

    def resolve(self, event_id, actor="OPERATOR", resolution_note=""):
        if not str(resolution_note).strip():
            raise ValueError(
                "A resolution note is required to resolve an event"
            )

        with self.session_factory.begin() as session:
            row = session.scalar(
                select(OperationalEvent)
                .where(OperationalEvent.event_id == str(event_id))
                .with_for_update()
            )

            if row is None:
                raise KeyError(f"Event not found: {event_id}")

            event = deepcopy(row.event_data)

            if event["status"] == "RESOLVED":
                return event

            now = utc_now()

            event["status"] = "RESOLVED"
            event["resolved_at"] = now
            event["resolved_by"] = str(actor)
            event["resolution_note"] = str(resolution_note)

            entry = {
                "action": "RESOLVED",
                "at": now,
                "actor": str(actor),
                "note": str(resolution_note),
            }

            event["history"].append(entry)

            row.status = "RESOLVED"
            row.event_data = deepcopy(event)
            session.add(_history_row(event_id, entry))

            return deepcopy(event)

    def summary(self):
        status_counts = {status: 0 for status in VALID_STATUSES}
        severity_counts = {severity: 0 for severity in VALID_SEVERITIES}

        with self.session_factory() as session:
            rows = session.execute(
                select(
                    OperationalEvent.status,
                    OperationalEvent.severity,
                    func.count(),
                ).group_by(
                    OperationalEvent.status,
                    OperationalEvent.severity,
                )
            ).all()

            total = 0
            for status, severity, count in rows:
                total += count
                if status in status_counts:
                    status_counts[status] += count
                if severity in severity_counts:
                    severity_counts[severity] += count

        return {
            "total_events": total,
            "status_counts": status_counts,
            "severity_counts": severity_counts,
            "unresolved_events": (
                status_counts["NEW"] + status_counts["ACKNOWLEDGED"]
            ),
            "critical_unresolved": self._critical_unresolved(),
        }

    def _critical_unresolved(self):
        with self.session_factory() as session:
            return session.scalar(
                select(func.count()).select_from(OperationalEvent).where(
                    OperationalEvent.severity == "CRITICAL",
                    OperationalEvent.status != "RESOLVED",
                )
            ) or 0

    def list_history(self, event_id):
        with self.session_factory() as session:
            rows = session.scalars(
                select(EventHistory)
                .where(EventHistory.event_id == str(event_id))
                .order_by(EventHistory.occurred_at.asc())
            ).all()

            return [deepcopy(row.history_data) for row in rows]
