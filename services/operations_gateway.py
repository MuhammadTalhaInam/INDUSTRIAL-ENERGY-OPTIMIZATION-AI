
"""Quality-gated integration between telemetry sources and operations workflow.

Only accepted, cursor-aligned telemetry windows may trigger operational screening.

V1 supports historical replay only. It does not connect to live industrial
systems, repair telemetry, or issue equipment-control commands.
"""

from __future__ import annotations
import logging

from typing import Any, Callable

import pandas as pd

from services.telemetry_source import HistoricalReplaySource
from services.telemetry_engine import validate_telemetry_history
from services.quality_gateway import QualityAwareTelemetryGateway


OPERATIONS_GATEWAY_VERSION = "1.0.0"

REQUIRED_COLUMNS = [
    "timestamp",
    "Usage_kWh",
    "Lagging_Current_Reactive.Power_kVarh",
    "Leading_Current_Reactive_Power_kVarh",
    "Lagging_Current_Power_Factor",
    "Leading_Current_Power_Factor",
    "CO2(tCO2)",
    "Load_Type",
]


class OperationsGatewayError(RuntimeError):
    """Raised when the integration layer cannot safely process a request."""


_operations_logger = logging.getLogger(__name__)
class QualityGatedOperationsRunner:
    """Run operational screening only after exact-window quality acceptance.

    For a selected cursor:
      1. Build the preceding window ending at that cursor.
      2. Read that window through a telemetry source.
      3. Apply the strict quality gateway.
      4. Compare the released records with the workflow's own cached history.
      5. Invoke process_cursor only after exact data alignment is confirmed.

    A rejected or mismatched batch never invokes the operational workflow.
    """

    def __init__(
        self,
        history: pd.DataFrame,
        workflow: Any,
        window_size: int = 96,
        expected_interval_minutes: int = 15,
        source_factory: Callable[..., Any] | None = None,
    ):
        if not isinstance(history, pd.DataFrame):
            raise TypeError("history must be a pandas DataFrame.")

        if not isinstance(window_size, int) or isinstance(window_size, bool):
            raise TypeError("window_size must be an integer.")

        if window_size < 1:
            raise ValueError("window_size must be at least 1.")

        if expected_interval_minutes < 1:
            raise ValueError("expected_interval_minutes must be positive.")

        missing = [
            column for column in REQUIRED_COLUMNS
            if column not in history.columns
        ]

        if missing:
            raise ValueError(
                "History is missing required columns: "
                + ", ".join(missing)
            )

        workflow_history = getattr(workflow, "history", None)

        if not isinstance(workflow_history, pd.DataFrame):
            raise TypeError(
                "Workflow must expose its validated cached history."
            )

        workflow_missing = [
            column for column in REQUIRED_COLUMNS
            if column not in workflow_history.columns
        ]

        if workflow_missing:
            raise OperationsGatewayError(
                "Workflow history is missing required columns: "
                + ", ".join(workflow_missing)
            )

        self.history = validate_telemetry_history(history)[
            REQUIRED_COLUMNS
        ].copy(deep=True)
        self.workflow = workflow
        self.window_size = int(window_size)
        self.expected_interval_minutes = int(
            expected_interval_minutes
        )
        self.source_factory = (
            source_factory or HistoricalReplaySource
        )

    def _blocked(
        self,
        cursor: int,
        reason: str,
        quality_response: dict | None = None,
        cleanup_metadata: dict | None = None,
    ) -> dict:
        response = quality_response or {}
        cleanup = cleanup_metadata or {
            "cleanup_attempted": False,
            "cleanup_status": "NOT_ATTEMPTED",
            "cleanup_error": None,
        }

        return {
            "status": "BLOCKED",
            "workflow_invoked": False,
            "cursor": cursor,
            "reason": str(reason),
            "gateway_version": OPERATIONS_GATEWAY_VERSION,
            "quality_gate": response.get("status", "NOT_ACCEPTED"),
            "quality_summary": response.get("quality_summary"),
            "quality_report": response.get("quality_report"),
            "records_released": response.get(
                "metadata", {}
            ).get("records_released", 0),
            "records_withheld": response.get(
                "metadata", {}
            ).get("records_withheld", 0),
            "cleanup_attempted": cleanup["cleanup_attempted"],
            "cleanup_status": cleanup["cleanup_status"],
            "cleanup_error": cleanup["cleanup_error"],
        }

    def process_cursor(self, cursor: int) -> dict:
        """Quality-check the exact cursor window before workflow execution."""

        if not isinstance(cursor, int) or isinstance(cursor, bool):
            raise TypeError("cursor must be an integer.")

        if cursor < 0 or cursor >= len(self.history):
            raise IndexError("cursor is outside history range.")

        start = max(0, cursor - self.window_size + 1)
        expected_window = self.history.iloc[
            start:cursor + 1
        ][REQUIRED_COLUMNS].copy(deep=True)

        expected_records = len(expected_window)

        # A new source instance per operation prevents stale or duplicated
        # replay cursor state between independent selected-cursor requests.
        try:
            source = self.source_factory(
                history=self.history.copy(deep=True),
                start_cursor=start,
                loop=False,
            )
        except Exception as exc:
            # No source was created; cleanup was not attempted.
            try:
                exc.cleanup_metadata = {
                    "cleanup_attempted": False,
                    "cleanup_status": "NOT_ATTEMPTED",
                    "cleanup_error": None,
                }
            except Exception:
                pass
            raise

        try:
            gateway = QualityAwareTelemetryGateway(
                source=source,
                expected_interval_minutes=self.expected_interval_minutes,
            )
        except Exception:
            # The source exists, but gateway construction failed before
            # the normal connect/read/finally lifecycle could begin.
            # Attempt one cleanup without masking the original exception.
            try:
                source.disconnect()
            except Exception as cleanup_exc:
                _operations_logger.warning(
                    "Telemetry source disconnect failed after "
                    "quality gateway construction failure.",
                    exc_info=True,
                    extra={
                        "cleanup_status": "failed",
                        "cleanup_error": type(cleanup_exc).__name__,
                        "component": "telemetry_source",
                    },
                )
            raise

        cleanup_attempted = False
        cleanup_status = "NOT_ATTEMPTED"
        cleanup_error = None
        processing_error = None
        original_error = None

        try:
            gateway.connect()
            response = gateway.read_batch(limit=expected_records)
        except Exception as exc:
            original_error = exc
            processing_error = OperationsGatewayError(
                f"Telemetry quality-gate read failed: {exc}"
            )
        finally:
            # Exactly one cleanup attempt. Cleanup must not mask
            # the original processing outcome.
            cleanup_attempted = True
            try:
                gateway.disconnect()
                cleanup_status = "SUCCEEDED"
            except Exception as cleanup_exc:
                cleanup_status = "FAILED"
                cleanup_error = type(cleanup_exc).__name__

                _operations_logger.warning(
                    "Telemetry source disconnect failed during "
                    "operations workflow cleanup.",
                    exc_info=True,
                    extra={
                        "cleanup_status": "failed",
                        "cleanup_error": cleanup_error,
                        "component": "telemetry_source",
                    },
                )

        cleanup_metadata = {
            "cleanup_attempted": cleanup_attempted,
            "cleanup_status": cleanup_status,
            "cleanup_error": cleanup_error,
        }

        if processing_error is not None:
            try:
                processing_error.cleanup_metadata = dict(cleanup_metadata)
            except Exception:
                pass
            raise processing_error from original_error

        if response.get("accepted") is not True:
            return self._blocked(
                cursor,
                "Telemetry quality assessment rejected the selected window.",
                response,
                cleanup_metadata=cleanup_metadata,
            )

        released = response.get("data")

        if not isinstance(released, pd.DataFrame):
            return self._blocked(
                cursor,
                "Quality gateway did not release a DataFrame.",
                response,
                cleanup_metadata=cleanup_metadata,
            )

        if len(released) != expected_records:
            return self._blocked(
                cursor,
                "Released record count does not match the requested window.",
                response,
                cleanup_metadata=cleanup_metadata,
            )

        released = released[REQUIRED_COLUMNS].reset_index(drop=True)
        expected_compare = expected_window.reset_index(drop=True)

        # Exact frame comparison prevents the gateway and workflow from
        # silently processing different observations or different windows.
        if not released.equals(expected_compare):
            return self._blocked(
                cursor,
                "Gateway batch does not exactly match the workflow input window.",
                response,
                cleanup_metadata=cleanup_metadata,
            )

        # Confirm workflow cache contains the same exact window as well.
        workflow_window = self.workflow.history.iloc[
            start:cursor + 1
        ][REQUIRED_COLUMNS].reset_index(drop=True)

        if not workflow_window.equals(expected_compare):
            return self._blocked(
                cursor,
                "Workflow cached history does not match the accepted telemetry window.",
                response,
                cleanup_metadata=cleanup_metadata,
            )

        # This is the only point where operational processing is invoked.
        try:
            result = self.workflow.process_cursor(cursor)
        except Exception as exc:
            # Cleanup has already been attempted before workflow execution.
            # Preserve the original exception and its traceback.
            try:
                exc.cleanup_metadata = dict(cleanup_metadata)
            except Exception:
                pass
            raise

        snapshot = result.get("snapshot", {})
        expected_last = expected_compare.iloc[-1]

        observed_timestamp = pd.Timestamp(snapshot.get("timestamp"))
        expected_timestamp = pd.Timestamp(expected_last["timestamp"])

        if observed_timestamp != expected_timestamp:
            error = OperationsGatewayError(
                "Workflow returned a different observation timestamp."
            )
            error.cleanup_metadata = dict(cleanup_metadata)
            raise error

        observed_energy = float(snapshot.get("energy_kwh"))
        expected_energy = float(expected_last["Usage_kWh"])

        if abs(observed_energy - expected_energy) > 1e-9:
            error = OperationsGatewayError(
                "Workflow energy value does not match accepted telemetry."
            )
            error.cleanup_metadata = dict(cleanup_metadata)
            raise error

        result["quality_gate"] = {
            "status": "ACCEPTED",
            "gateway_version": OPERATIONS_GATEWAY_VERSION,
            "quality_summary": response.get("quality_summary"),
            "records_checked": expected_records,
            "records_released": response.get(
                "metadata", {}
            ).get("records_released", 0),
            "records_withheld": 0,
            "window_start_cursor": start,
            "window_end_cursor": cursor,
            "window_start_timestamp": str(
                expected_compare.iloc[0]["timestamp"]
            ),
            "window_end_timestamp": str(expected_timestamp),
            "exact_window_match": True,
            "workflow_observation_match": True,
            "source_mode": response.get(
                "metadata", {}
            ).get("source_metadata", {}).get(
                "source_mode", "UNKNOWN"
            ),
            "is_live": False,
            "is_simulated": True,
        }

        return {
            "status": "PROCESSED",
            "workflow_invoked": True,
            "cursor": cursor,
            "result": result,
            "quality_gate": result["quality_gate"],
            "gateway_version": OPERATIONS_GATEWAY_VERSION,
            "cleanup_attempted": cleanup_metadata["cleanup_attempted"],
            "cleanup_status": cleanup_metadata["cleanup_status"],
            "cleanup_error": cleanup_metadata["cleanup_error"],
        }
