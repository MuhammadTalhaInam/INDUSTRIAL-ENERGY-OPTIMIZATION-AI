
"""
Industrial Energy AI — Integrated Operational Workflow

Coordinates:
1. Historical telemetry replay
2. Operating baseline and screening
3. Alert/event management
4. Engineering recommendations
5. Event/recommendation traceability

This is advisory decision support. It does not control plant equipment.
"""

from pathlib import Path
from copy import deepcopy
import pandas as pd

from services.telemetry_engine import (
    validate_telemetry_history,
    get_replay_snapshot,
    get_replay_window,
    advance_replay_cursor,
)

from services.operations_intelligence import (
    build_operating_baseline,
    evaluate_operating_snapshot,
)

from services.alert_management import AlertManager
from services.database.alert_adapter import AlertRepositoryAdapter

from services.recommendation_engine import build_recommendations


ENGINE_VERSION = "1.0.0"


def _recommendation_code_for_alert(alert):
    """
    Map the screening engine's alert_id values to recommendation-engine codes.
    """
    original = str(alert.get("alert_id", "UNKNOWN")).upper()

    aliases = {
        "ENERGY_EXTREME": "ENERGY_HIGH",
        "ENERGY_ELEVATED": "ENERGY_HIGH",
        "POWER_FACTOR_LOW_CRITICAL": "POWER_FACTOR_LOW_CRITICAL",
        "POWER_FACTOR_LOW": "POWER_FACTOR_LOW",
        "REACTIVE_INTENSITY_HIGH": "REACTIVE_INTENSITY_HIGH",
    }

    return aliases.get(original, original)


def _recommendation_codes_for_alert(alert):
    """
    Map a screening alert to its expected recommendation code.

    Used only for traceability; it does not create recommendations.
    """
    original = str(alert.get("alert_id", "UNKNOWN")).upper()

    mapping = {
        "ENERGY_EXTREME": ["REVIEW_HIGH_ENERGY_CONSUMPTION"],
        "ENERGY_ELEVATED": ["REVIEW_HIGH_ENERGY_CONSUMPTION"],
        "POWER_FACTOR_LOW_CRITICAL": ["REVIEW_POWER_FACTOR"],
        "POWER_FACTOR_LOW": ["REVIEW_POWER_FACTOR"],
        "REACTIVE_INTENSITY_HIGH": [
            "REVIEW_REACTIVE_POWER_INTENSITY"
        ],
    }

    return mapping.get(
        original,
        [f"REVIEW_{original[:70]}"]
    )


def _normalise_for_event_manager(alert, snapshot):
    """
    Preserve the original screening alert while supplying the exact
    field names expected by AlertManager.
    """
    result = deepcopy(alert)

    original_code = str(
        alert.get("alert_id", "UNCLASSIFIED")
    )

    result["alert_code"] = original_code
    result["code"] = original_code
    result["title"] = alert.get(
        "title", "Operational advisory"
    )
    result["observed_at"] = str(snapshot["timestamp"])
    result["source_mode"] = snapshot.get(
        "source_mode", "HISTORICAL_REPLAY_DEMO"
    )
    result["is_simulated"] = bool(
        snapshot.get("is_simulated", True)
    )
    result["is_live"] = bool(
        snapshot.get("is_live", False)
    )

    return result


def _normalise_for_recommendations(alert):
    """
    Give the recommendation engine a compatible alert code.
    """
    result = deepcopy(alert)
    result["code"] = _recommendation_code_for_alert(alert)
    return result


class OperationalWorkflow:
    """
    Stateful workflow coordinator.

    The validated history and baseline are cached for this instance.
    The AlertManager persists events using its configured JSON path.
    """

    def __init__(
        self,
        history,
        alert_storage_path,
        pf_warning_threshold=85.0,
        pf_critical_threshold=75.0,
        window_size=96,
        alert_repository=None,
    ):
        self.history = validate_telemetry_history(history)

        self.baseline = build_operating_baseline(
            self.history
        )

        if alert_repository is None:
            if alert_storage_path is None:
                raise ValueError(
                    "alert_storage_path is required when using JSON storage."
                )

            self.alert_manager = AlertManager(
                str(alert_storage_path)
            )
            self.alert_backend = "JSON"

        else:
            self.alert_manager = AlertRepositoryAdapter(
                alert_repository
            )
            self.alert_backend = getattr(
                alert_repository,
                "backend_name",
                "INJECTED_REPOSITORY",
            )

        self.pf_warning_threshold = float(
            pf_warning_threshold
        )
        self.pf_critical_threshold = float(
            pf_critical_threshold
        )
        self.window_size = int(window_size)

        if self.window_size < 1:
            raise ValueError("window_size must be at least 1.")

        if not (
            0 < self.pf_critical_threshold
            < self.pf_warning_threshold <= 100
        ):
            raise ValueError("Invalid power-factor thresholds.")

    def process_cursor(self, cursor):
        """
        Run a complete operational cycle for one historical replay cursor.
        """

        snapshot = get_replay_snapshot(
            self.history, cursor
        )

        replay = get_replay_window(
            self.history,
            cursor,
            window_size=self.window_size,
        )

        screening = evaluate_operating_snapshot(
            snapshot,
            self.baseline,
            pf_warning_threshold=self.pf_warning_threshold,
            pf_critical_threshold=self.pf_critical_threshold,
        )

        original_alerts = screening["alerts"]

        # Prepare event-manager-compatible alerts.
        event_alerts = [
            _normalise_for_event_manager(alert, snapshot)
            for alert in original_alerts
        ]

        ingestion = self.alert_manager.ingest_alerts(
            event_alerts,
            snapshot,
        )

        # Map original alert code + observation timestamp to event IDs.
        all_events = self.alert_manager.list_events(
            status=None,
            severity=None,
            limit=None,
        )

        event_lookup = {}

        for event in all_events:
            key = (
                str(event.get("alert_code")),
                str(event.get("observed_at")),
            )
            event_lookup[key] = event

        alert_event_links = []

        for alert in original_alerts:
            key = (
                str(alert.get("alert_id", "UNCLASSIFIED")),
                str(snapshot["timestamp"]),
            )

            event = event_lookup.get(key)

            alert_event_links.append({
                "alert_id": alert.get("alert_id"),
                "event_id": event.get("event_id") if event else None,
                "event_status": event.get("status") if event else None,
            })

        # Normalize baseline names to those accepted by the
        # recommendation engine.
        recommendation_baseline = {
            "energy_p95": self.baseline["energy_p95_kwh"],
            "energy_p99": self.baseline["energy_p99_kwh"],
            "reactive_ratio_p95": self.baseline[
                "reactive_ratio_p95"
            ],
        }

        recommendation_alerts = [
            _normalise_for_recommendations(alert)
            for alert in original_alerts
        ]

        recommendation_report = build_recommendations(
            observation=snapshot,
            baseline=recommendation_baseline,
            alerts=recommendation_alerts,
        )

        # Attach event IDs to each recommendation.
        recommendation_items = deepcopy(
            recommendation_report["recommendations"]
        )

        recommendation_event_links = []

        for recommendation in recommendation_items:
            related_ids = []

            for alert, link in zip(
                original_alerts, alert_event_links
            ):
                expected_codes = _recommendation_codes_for_alert(
                    alert
                )

                if recommendation["code"] in expected_codes:
                    if link["event_id"]:
                        related_ids.append(link["event_id"])

            recommendation["related_event_ids"] = sorted(
                set(related_ids)
            )

            recommendation_event_links.append({
                "recommendation_id": recommendation[
                    "recommendation_id"
                ],
                "recommendation_code": recommendation["code"],
                "related_event_ids": recommendation[
                    "related_event_ids"
                ],
            })

        return {
            "workflow_version": ENGINE_VERSION,
            "snapshot": snapshot,
            "replay": {
                "window_records": replay["window_records"],
                "window_start": str(
                    replay["window"]["timestamp"].iloc[0]
                ),
                "window_end": str(
                    replay["window"]["timestamp"].iloc[-1]
                ),
                "window_size_requested": self.window_size,
            },
            "baseline": deepcopy(self.baseline),
            "screening": screening,
            "event_ingestion": ingestion,
            "event_summary": self.alert_manager.summary(),
            "alert_event_links": alert_event_links,
            "recommendations": recommendation_items,
            "recommendation_event_links": recommendation_event_links,
            "source_metadata": {
                "source_mode": snapshot["source_mode"],
                "is_live": False,
                "is_simulated": True,
                "equipment_control_enabled": False,
            },
            "limitations": [
                "Historical replay is not live plant telemetry.",
                "Threshold breaches are screening results, not fault diagnoses.",
                "Recommendations require qualified human review.",
                "JSON event storage is suitable for this MVP test, "
                "not concurrent multi-user production deployment.",
            ],
        }

    def advance(self, cursor, step=1, loop=False):
        return advance_replay_cursor(
            cursor,
            len(self.history),
            step=step,
            loop=loop,
        )

    def get_events(self, status=None, severity=None, limit=None):
        return self.alert_manager.list_events(
            status=status,
            severity=severity,
            limit=limit,
        )

    def acknowledge_event(self, event_id, actor, note=""):
        return self.alert_manager.acknowledge(
            event_id,
            actor=actor,
            note=note,
        )

    def resolve_event(self, event_id, actor, resolution_note):
        return self.alert_manager.resolve(
            event_id,
            actor=actor,
            resolution_note=resolution_note,
        )

    def get_summary(self):
        return self.alert_manager.summary()
