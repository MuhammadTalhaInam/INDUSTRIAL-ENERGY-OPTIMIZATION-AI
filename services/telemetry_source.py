"""Industrial telemetry source abstraction.

V1 provides a historical replay adapter only.
It does not connect to PLC, SCADA, MQTT or OPC-UA systems.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from copy import deepcopy
from typing import Any

import pandas as pd

from services.telemetry_engine import (
    validate_telemetry_history,
    get_replay_snapshot,
    advance_replay_cursor,
)


SOURCE_API_VERSION = "1.0.0"


class TelemetrySourceError(RuntimeError):
    """Raised when a telemetry source cannot serve a request."""


class TelemetrySource(ABC):
    """Common interface for replaceable telemetry data sources."""

    @abstractmethod
    def connect(self) -> dict:
        pass

    @abstractmethod
    def disconnect(self) -> dict:
        pass

    @abstractmethod
    def read_latest(self) -> dict:
        pass

    @abstractmethod
    def read_batch(self, limit: int = 100) -> dict:
        pass

    @abstractmethod
    def health(self) -> dict:
        pass


class HistoricalReplaySource(TelemetrySource):
    """Validated historical dataset exposed through a source interface."""

    SOURCE_MODE = "HISTORICAL_REPLAY_DEMO"

    def __init__(
        self,
        history: pd.DataFrame,
        start_cursor: int = 0,
        loop: bool = False,
    ):
        self._history = validate_telemetry_history(history)

        if not isinstance(start_cursor, int):
            raise TypeError("start_cursor must be an integer.")

        if start_cursor < 0 or start_cursor >= len(self._history):
            raise IndexError("start_cursor is outside dataset range.")

        self._cursor = start_cursor
        self._loop = bool(loop)
        self._connected = False
        self._records_read = 0

    @property
    def total_records(self) -> int:
        return len(self._history)

    @property
    def cursor(self) -> int:
        return self._cursor

    def connect(self) -> dict:
        self._connected = True
        return {
            "connected": True,
            "source_mode": self.SOURCE_MODE,
            "api_version": SOURCE_API_VERSION,
            "is_live": False,
            "is_simulated": True,
        }

    def disconnect(self) -> dict:
        self._connected = False
        return {
            "connected": False,
            "source_mode": self.SOURCE_MODE,
        }

    def _require_connection(self):
        if not self._connected:
            raise TelemetrySourceError(
                "Telemetry source is disconnected. Call connect() first."
            )

    def read_latest(self) -> dict:
        self._require_connection()

        snapshot = get_replay_snapshot(
            self._history,
            self._cursor,
        )

        self._records_read += 1

        return {
            "data": snapshot,
            "metadata": {
                "source_mode": self.SOURCE_MODE,
                "source_api_version": SOURCE_API_VERSION,
                "cursor": self._cursor,
                "is_live": False,
                "is_simulated": True,
            },
        }

    def read_next(self) -> dict:
        """Read current record and advance the replay cursor."""

        result = self.read_latest()

        self._cursor = advance_replay_cursor(
            self._cursor,
            self.total_records,
            step=1,
            loop=self._loop,
        )

        return result

    def read_batch(self, limit: int = 100) -> dict:
        self._require_connection()

        if not isinstance(limit, int) or isinstance(limit, bool):
            raise TypeError("limit must be an integer.")

        if limit < 1:
            raise ValueError("limit must be at least 1.")

        start = self._cursor
        end = min(start + limit, self.total_records)

        batch = self._history.iloc[start:end].copy()

        self._records_read += len(batch)

        if self._loop and end == self.total_records:
            self._cursor = 0
        else:
            self._cursor = min(end, self.total_records - 1)

        return {
            "data": batch,
            "metadata": {
                "source_mode": self.SOURCE_MODE,
                "source_api_version": SOURCE_API_VERSION,
                "start_cursor": start,
                "end_cursor": end - 1 if len(batch) else None,
                "records_returned": len(batch),
                "is_live": False,
                "is_simulated": True,
            },
        }

    def health(self) -> dict:
        return {
            "status": "CONNECTED" if self._connected else "DISCONNECTED",
            "source_mode": self.SOURCE_MODE,
            "source_api_version": SOURCE_API_VERSION,
            "is_live": False,
            "is_simulated": True,
            "total_records": self.total_records,
            "current_cursor": self._cursor,
            "records_read": self._records_read,
            "loop_enabled": self._loop,
        }


def source_capability_registry() -> dict:
    """Report implemented and planned source capabilities honestly."""

    return {
        "api_version": SOURCE_API_VERSION,
        "implemented": [
            "HISTORICAL_REPLAY",
        ],
        "planned_not_implemented": [
            "MQTT",
            "OPC_UA",
            "PLC_GATEWAY",
            "SCADA_CONNECTOR",
        ],
        "equipment_control_enabled": False,
        "live_telemetry_available": False,
    }
