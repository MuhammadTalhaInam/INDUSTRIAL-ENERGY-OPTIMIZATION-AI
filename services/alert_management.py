
"""
Industrial Energy AI — Alert & Event Management Engine.

Manages operational alert lifecycle:
NEW -> ACKNOWLEDGED -> RESOLVED

This module manages software-generated advisory events.
It does not establish real machine faults or issue control commands.
"""

from __future__ import annotations

from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Optional
import hashlib
import json
import os
import tempfile
import uuid


VALID_STATUSES = {"NEW", "ACKNOWLEDGED", "RESOLVED"}
VALID_SEVERITIES = {"INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _first(mapping: dict, keys: tuple, default=None):
    for key in keys:
        value = mapping.get(key)
        if value is not None and value != "":
            return value
    return default


def _normalise_severity(value: Any) -> str:
    severity = str(value or "INFO").upper().strip()

    aliases = {
        "WARNING": "MEDIUM",
        "WARN": "MEDIUM",
        "ERROR": "HIGH",
        "URGENT": "CRITICAL",
    }

    severity = aliases.get(severity, severity)

    if severity not in VALID_SEVERITIES:
        return "INFO"

    return severity


class AlertManager:
    """
    Persistent operational event manager.

    Storage uses a local JSON file. In a deployed multi-user environment,
    replace this storage adapter with a transactional database.
    """

    def __init__(self, storage_path: Optional[str] = None):
        self.storage_path = (
            Path(storage_path)
            if storage_path
            else None
        )

        self.events = []

        if self.storage_path:
            self.storage_path.parent.mkdir(
                parents=True, exist_ok=True
            )
            self._load()

    def _load(self):
        if not self.storage_path.exists():
            self.events = []
            return

        try:
            payload = json.loads(
                self.storage_path.read_text(encoding="utf-8")
            )

            if not isinstance(payload, dict):
                raise ValueError("Invalid event store structure")

            events = payload.get("events", [])

            if not isinstance(events, list):
                raise ValueError("Invalid events collection")

            self.events = events

        except Exception as exc:
            raise RuntimeError(
                f"Unable to load alert event store: {exc}"
            ) from exc

    def _save(self):
        if self.storage_path is None:
            return

        payload = {
            "schema_version": 1,
            "updated_at": utc_now(),
            "events": self.events,
        }

        fd, temporary_path = tempfile.mkstemp(
            prefix="alert_events_",
            suffix=".tmp",
            dir=str(self.storage_path.parent),
        )

        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(
                    payload,
                    handle,
                    indent=2,
                    ensure_ascii=False,
                )
                handle.flush()
                os.fsync(handle.fileno())

            os.replace(temporary_path, self.storage_path)

        finally:
            if os.path.exists(temporary_path):
                os.remove(temporary_path)

    @staticmethod
    def _fingerprint(alert: dict, source_mode: str) -> str:
        code = _first(
            alert,
            ("alert_code", "code", "rule_id", "type"),
            "UNCLASSIFIED",
        )

        metric = _first(
            alert,
            ("metric", "metric_name", "parameter"),
            "UNKNOWN",
        )

        observed_at = _first(
            alert,
            ("observed_at", "timestamp", "event_time"),
            "UNSPECIFIED_TIME",
        )

        evidence = _first(
            alert,
            ("evidence", "message", "description"),
            "",
        )

        raw = "|".join([
            str(code),
            str(metric),
            str(observed_at),
            str(source_mode),
            str(evidence),
        ])

        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def ingest_alerts(
        self,
        alerts: list,
        snapshot: Optional[dict] = None,
    ) -> dict:
        """
        Ingest alert dictionaries.

        Exact duplicate fingerprints are suppressed.
        Different timestamps remain separate events.
        """

        if not isinstance(alerts, (list, tuple)):
            raise TypeError("alerts must be a list or tuple")

        snapshot = snapshot or {}

        if not isinstance(snapshot, dict):
            raise TypeError("snapshot must be a dictionary")

        created = []
        suppressed = []

        for alert in alerts:
            if not isinstance(alert, dict):
                raise TypeError("Every alert must be a dictionary")

            source_mode = str(
                _first(
                    alert,
                    ("source_mode",),
                    snapshot.get(
                        "source_mode",
                        "UNSPECIFIED_SOURCE",
                    ),
                )
            )

            fingerprint = self._fingerprint(
                alert, source_mode
            )

            existing = next(
                (
                    event for event in self.events
                    if event.get("fingerprint") == fingerprint
                ),
                None,
            )

            if existing:
                suppressed.append(existing["event_id"])
                continue

            event_id = str(uuid.uuid4())
            created_at = utc_now()

            severity = _normalise_severity(
                _first(
                    alert,
                    ("severity", "priority", "level"),
                    "INFO",
                )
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
                        alert,
                        ("title", "name", "message"),
                        "Operational advisory",
                    )
                ),
                "severity": severity,
                "status": "NEW",
                "metric": str(
                    _first(
                        alert,
                        ("metric", "metric_name", "parameter"),
                        "UNKNOWN",
                    )
                ),
                "evidence": str(
                    _first(
                        alert,
                        ("evidence", "message", "description"),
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
                "history": [
                    {
                        "action": "CREATED",
                        "at": created_at,
                        "actor": "SYSTEM",
                        "note": "Alert ingested into event manager.",
                    }
                ],
            }

            self.events.append(event)
            created.append(event_id)

        if created:
            self._save()

        return {
            "created_count": len(created),
            "suppressed_count": len(suppressed),
            "created_event_ids": created,
            "suppressed_event_ids": suppressed,
        }

    def acknowledge(
        self,
        event_id: str,
        actor: str = "OPERATOR",
        note: str = "",
    ) -> dict:
        event = self._find(event_id)

        if event["status"] == "RESOLVED":
            raise ValueError("Resolved events cannot be acknowledged")

        if event["status"] == "ACKNOWLEDGED":
            return event.copy()

        now = utc_now()

        event["status"] = "ACKNOWLEDGED"
        event["acknowledged_at"] = now
        event["acknowledged_by"] = str(actor)

        event["history"].append({
            "action": "ACKNOWLEDGED",
            "at": now,
            "actor": str(actor),
            "note": str(note),
        })

        self._save()
        return event.copy()

    def resolve(
        self,
        event_id: str,
        actor: str = "OPERATOR",
        resolution_note: str = "",
    ) -> dict:
        if not str(resolution_note).strip():
            raise ValueError(
                "A resolution note is required to resolve an event"
            )

        event = self._find(event_id)

        if event["status"] == "RESOLVED":
            return event.copy()

        now = utc_now()

        event["status"] = "RESOLVED"
        event["resolved_at"] = now
        event["resolved_by"] = str(actor)
        event["resolution_note"] = str(resolution_note)

        event["history"].append({
            "action": "RESOLVED",
            "at": now,
            "actor": str(actor),
            "note": str(resolution_note),
        })

        self._save()
        return event.copy()

    def _find(self, event_id: str) -> dict:
        for event in self.events:
            if event.get("event_id") == event_id:
                return event

        raise KeyError(f"Event not found: {event_id}")

    def get_event(self, event_id: str) -> dict:
        return self._find(event_id).copy()

    def list_events(
        self,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list:
        results = list(self.events)

        if status:
            status = status.upper()
            if status not in VALID_STATUSES:
                raise ValueError(f"Invalid status: {status}")
            results = [
                event for event in results
                if event["status"] == status
            ]

        if severity:
            severity = _normalise_severity(severity)
            results = [
                event for event in results
                if event["severity"] == severity
            ]

        results.sort(
            key=lambda event: event.get("created_at", ""),
            reverse=True,
        )

        if limit is not None:
            if limit < 0:
                raise ValueError("limit cannot be negative")
            results = results[:limit]

        return [event.copy() for event in results]

    def summary(self) -> dict:
        status_counts = {
            status: 0 for status in VALID_STATUSES
        }

        severity_counts = {
            severity: 0 for severity in VALID_SEVERITIES
        }

        for event in self.events:
            status = event.get("status", "NEW")
            severity = event.get("severity", "INFO")

            if status in status_counts:
                status_counts[status] += 1

            if severity in severity_counts:
                severity_counts[severity] += 1

        return {
            "total_events": len(self.events),
            "status_counts": status_counts,
            "severity_counts": severity_counts,
            "unresolved_events": (
                status_counts["NEW"]
                + status_counts["ACKNOWLEDGED"]
            ),
            "critical_unresolved": sum(
                1 for event in self.events
                if event.get("severity") == "CRITICAL"
                and event.get("status") != "RESOLVED"
            ),
        }
