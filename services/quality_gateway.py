
"""Quality-aware gateway for industrial telemetry sources.

The gateway evaluates incoming telemetry before releasing it
to downstream consumers.

This module does not repair readings, control equipment,
or establish that a physical sensor is accurate.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from services.data_quality_engine import (
    assess_telemetry_quality,
    get_quality_summary,
)


GATEWAY_VERSION = "1.0.0"


class QualityGatewayError(RuntimeError):
    """Raised when the quality gateway cannot process a source response."""


class QualityAwareTelemetryGateway:
    """Apply a strict quality gate to an existing telemetry source.

    A batch is accepted only when:
      - the quality assessment status is PASS;
      - issue_count equals zero;
      - no critical findings are reported.

    Rejected readings are not released through the data field.
    The gateway does not modify or automatically repair source data.
    """

    def __init__(
        self,
        source: Any,
        expected_interval_minutes: int = 15,
        sample_limit: int = 10,
    ):
        if source is None:
            raise ValueError("A telemetry source is required.")

        if expected_interval_minutes <= 0:
            raise ValueError(
                "expected_interval_minutes must be positive."
            )

        if sample_limit < 1:
            raise ValueError("sample_limit must be positive.")

        required_methods = (
            "connect",
            "disconnect",
            "read_batch",
            "read_latest",
            "health",
        )

        missing = [
            name for name in required_methods
            if not callable(getattr(source, name, None))
        ]

        if missing:
            raise TypeError(
                "Source does not implement required methods: "
                + ", ".join(missing)
            )

        self._source = source
        self.expected_interval_minutes = int(
            expected_interval_minutes
        )
        self.sample_limit = int(sample_limit)

    def connect(self):
        return self._source.connect()

    def disconnect(self):
        return self._source.disconnect()

    def _evaluate(
        self,
        frame: pd.DataFrame,
        source_metadata: dict | None = None,
    ) -> dict:

        if not isinstance(frame, pd.DataFrame):
            raise QualityGatewayError(
                "Source telemetry must be a pandas DataFrame."
            )

        # Assess a copy; never pass a mutable reference downstream.
        assessment_input = frame.copy(deep=True)

        try:
            report = assess_telemetry_quality(
                assessment_input,
                expected_interval_minutes=(
                    self.expected_interval_minutes
                ),
                sample_limit=self.sample_limit,
            )
        except Exception as exc:
            raise QualityGatewayError(
                f"Quality assessment failed: {exc}"
            ) from exc

        summary = get_quality_summary(report)

        accepted = (
            report.get("assessment_status") == "PASS"
            and report.get("issue_count") == 0
            and not report.get("metrics", {}).get(
                "has_critical_findings", False
            )
        )

        metadata = {
            "gateway_version": GATEWAY_VERSION,
            "quality_gate": "ACCEPTED" if accepted else "REJECTED",
            "source_metadata": source_metadata or {},
            "records_received": int(len(frame)),
            "records_released": int(len(frame)) if accepted else 0,
            "records_withheld": 0 if accepted else int(len(frame)),
            "is_live": bool(
                (source_metadata or {}).get("is_live", False)
            ),
            "is_simulated": bool(
                (source_metadata or {}).get("is_simulated", False)
            ),
        }

        return {
            # Rejected data is deliberately not exposed here.
            "data": frame.copy(deep=True) if accepted else None,
            "accepted": bool(accepted),
            "status": "ACCEPTED" if accepted else "REJECTED",
            "quality_report": report,
            "quality_summary": summary,
            "metadata": metadata,
        }

    def read_batch(self, limit: int = 100) -> dict:
        if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
            raise ValueError("limit must be a positive integer.")

        try:
            response = self._source.read_batch(limit=limit)
        except Exception:
            raise

        if not isinstance(response, dict):
            raise QualityGatewayError(
                "Source batch response must be a dictionary."
            )

        if "data" not in response:
            raise QualityGatewayError(
                "Source batch response has no data field."
            )

        return self._evaluate(
            response["data"],
            response.get("metadata", {}),
        )

    def read_latest(self) -> dict:
        try:
            response = self._source.read_latest()
        except Exception:
            raise

        if not isinstance(response, dict):
            raise QualityGatewayError(
                "Source latest response must be a dictionary."
            )

        raw_data = response.get("data")

        if isinstance(raw_data, pd.DataFrame):
            frame = raw_data.copy(deep=True)
        elif isinstance(raw_data, dict):
            frame = pd.DataFrame([raw_data])
        else:
            raise QualityGatewayError(
                "Latest telemetry must be a dictionary or DataFrame."
            )

        return self._evaluate(
            frame,
            response.get("metadata", {}),
        )

    def read_next(self) -> dict:
        reader = getattr(self._source, "read_next", None)

        if not callable(reader):
            raise QualityGatewayError(
                "This source does not implement read_next()."
            )

        response = reader()

        if not isinstance(response, dict) or "data" not in response:
            raise QualityGatewayError(
                "Source next-record response is invalid."
            )

        raw_data = response["data"]

        if isinstance(raw_data, pd.DataFrame):
            frame = raw_data.copy(deep=True)
        elif isinstance(raw_data, dict):
            frame = pd.DataFrame([raw_data])
        else:
            raise QualityGatewayError(
                "Next telemetry must be a dictionary or DataFrame."
            )

        return self._evaluate(
            frame,
            response.get("metadata", {}),
        )

    def health(self) -> dict:
        source_health = self._source.health()

        return {
            "gateway_version": GATEWAY_VERSION,
            "gateway_status": "READY",
            "quality_gate_enabled": True,
            "automatic_repair": False,
            "source_health": source_health,
        }
