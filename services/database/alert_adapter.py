"""Compatibility adapter for operational event repositories.

Preserves the public AlertManager-style interface expected by
OperationalWorkflow while allowing an injected persistent repository.

This adapter does not implement authentication or authorization.
"""

from copy import deepcopy
from collections.abc import Mapping


class AlertRepositoryAdapter:
    """Expose the legacy event-manager contract over a repository."""

    backend_name = "INJECTED_REPOSITORY"

    REQUIRED_INGEST_KEYS = (
        "created_count",
        "suppressed_count",
        "created_event_ids",
        "suppressed_event_ids",
    )

    REQUIRED_SUMMARY_KEYS = (
        "total_events",
        "status_counts",
        "severity_counts",
        "unresolved_events",
        "critical_unresolved",
    )

    def __init__(self, repository):
        if repository is None:
            raise TypeError("repository is required")

        required_methods = (
            "ingest_alerts",
            "acknowledge",
            "resolve",
            "get_event",
            "list_events",
            "summary",
        )

        missing = [
            name for name in required_methods
            if not callable(getattr(repository, name, None))
        ]

        if missing:
            raise TypeError(
                "Repository is missing required methods: "
                + ", ".join(missing)
            )

        self.repository = repository

    def ingest_alerts(self, alerts, snapshot=None):
        result = self.repository.ingest_alerts(
            alerts,
            snapshot=snapshot,
        )

        if not isinstance(result, Mapping):
            raise TypeError("Repository ingestion result must be a mapping")

        missing = [
            key for key in self.REQUIRED_INGEST_KEYS
            if key not in result
        ]

        if missing:
            raise ValueError(
                "Repository ingestion contract missing: "
                + ", ".join(missing)
            )

        created_ids = result["created_event_ids"]
        suppressed_ids = result["suppressed_event_ids"]

        if not isinstance(created_ids, (list, tuple)):
            raise TypeError("created_event_ids must be a list or tuple")

        if not isinstance(suppressed_ids, (list, tuple)):
            raise TypeError("suppressed_event_ids must be a list or tuple")

        created_count = result["created_count"]
        suppressed_count = result["suppressed_count"]

        if (
            isinstance(created_count, bool)
            or not isinstance(created_count, int)
            or isinstance(suppressed_count, bool)
            or not isinstance(suppressed_count, int)
        ):
            raise TypeError("Ingestion counts must be integers")

        if created_count != len(created_ids):
            raise ValueError("created_count does not match created_event_ids")

        if suppressed_count != len(suppressed_ids):
            raise ValueError(
                "suppressed_count does not match suppressed_event_ids"
            )

        # Return the exact legacy public contract.
        return {
            "created_count": created_count,
            "suppressed_count": suppressed_count,
            "created_event_ids": list(created_ids),
            "suppressed_event_ids": list(suppressed_ids),
        }

    def get_event(self, event_id):
        event = self.repository.get_event(event_id)

        if not isinstance(event, Mapping):
            raise TypeError("get_event must return an event mapping")

        if "event_id" not in event or "status" not in event:
            raise ValueError("Event is missing event_id or status")

        return deepcopy(dict(event))

    def list_events(self, status=None, severity=None, limit=None):
        events = self.repository.list_events(
            status=status,
            severity=severity,
            limit=limit,
        )

        if not isinstance(events, (list, tuple)):
            raise TypeError("list_events must return a list or tuple")

        normalized = []

        for event in events:
            if not isinstance(event, Mapping):
                raise TypeError("Every listed event must be a mapping")

            if "event_id" not in event or "status" not in event:
                raise ValueError(
                    "Listed event is missing event_id or status"
                )

            normalized.append(deepcopy(dict(event)))

        return normalized

    def acknowledge(self, event_id, actor="OPERATOR", note=""):
        event = self.repository.acknowledge(
            event_id,
            actor=actor,
            note=note,
        )

        if not isinstance(event, Mapping):
            raise TypeError("acknowledge must return an event mapping")

        return deepcopy(dict(event))

    def resolve(self, event_id, actor="OPERATOR", resolution_note=""):
        event = self.repository.resolve(
            event_id,
            actor=actor,
            resolution_note=resolution_note,
        )

        if not isinstance(event, Mapping):
            raise TypeError("resolve must return an event mapping")

        return deepcopy(dict(event))

    def summary(self):
        result = self.repository.summary()

        if not isinstance(result, Mapping):
            raise TypeError("summary must return a mapping")

        missing = [
            key for key in self.REQUIRED_SUMMARY_KEYS
            if key not in result
        ]

        if missing:
            raise ValueError(
                "Summary contract missing: " + ", ".join(missing)
            )

        return deepcopy(dict(result))

    def list_history(self, event_id):
        method = getattr(self.repository, "list_history", None)

        if not callable(method):
            raise NotImplementedError(
                "This repository does not expose list_history"
            )

        history = method(event_id)

        if not isinstance(history, (list, tuple)):
            raise TypeError("list_history must return a list or tuple")

        return deepcopy(list(history))
