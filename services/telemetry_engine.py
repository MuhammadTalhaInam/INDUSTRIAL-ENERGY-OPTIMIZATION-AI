"""Historical telemetry replay engine.

This module does NOT connect to real industrial sensors.
It exposes historical data as an explicitly labelled demonstration stream.
"""

import numpy as np
import pandas as pd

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

NUMERIC_COLUMNS = [
    "Usage_kWh",
    "Lagging_Current_Reactive.Power_kVarh",
    "Leading_Current_Reactive_Power_kVarh",
    "Lagging_Current_Power_Factor",
    "Leading_Current_Power_Factor",
    "CO2(tCO2)",
]


def validate_telemetry_history(history):
    """Validate and normalize historical 15-minute telemetry."""

    if not isinstance(history, pd.DataFrame):
        raise TypeError("Telemetry history must be a pandas DataFrame.")

    missing = [c for c in REQUIRED_COLUMNS if c not in history.columns]
    if missing:
        raise ValueError(f"Missing telemetry columns: {missing}")

    data = history.copy()

    data["timestamp"] = pd.to_datetime(
        data["timestamp"], errors="coerce"
    )

    if data["timestamp"].isna().any():
        raise ValueError("Invalid telemetry timestamps detected.")

    data = data.sort_values("timestamp").reset_index(drop=True)

    if data["timestamp"].duplicated().any():
        raise ValueError("Duplicate telemetry timestamps detected.")

    for column in NUMERIC_COLUMNS:
        data[column] = pd.to_numeric(
            data[column], errors="coerce"
        )

    values = data[NUMERIC_COLUMNS].to_numpy(dtype=float)

    if not np.isfinite(values).all():
        raise ValueError("Telemetry contains missing or infinite values.")

    if (data["Usage_kWh"] < 0).any():
        raise ValueError("Negative energy consumption is invalid.")

    if (data["CO2(tCO2)"] < 0).any():
        raise ValueError("Negative recorded CO2 values are invalid.")

    if len(data) > 1:
        intervals = data["timestamp"].diff().dropna()
        if not (intervals == pd.Timedelta(minutes=15)).all():
            raise ValueError(
                "Telemetry history must contain continuous "
                "15-minute intervals."
            )

    return data


def get_replay_snapshot(history, cursor):
    """Return one historical observation with explicit demo labelling."""

    data = validate_telemetry_history(history)

    if not isinstance(cursor, (int, np.integer)):
        raise TypeError("Replay cursor must be an integer.")

    if cursor < 0 or cursor >= len(data):
        raise IndexError("Replay cursor is outside the history range.")

    row = data.iloc[int(cursor)]

    return {
        "timestamp": row["timestamp"],
        "energy_kwh": float(row["Usage_kWh"]),
        "equivalent_average_power_kw": float(row["Usage_kWh"]) * 4.0,
        "lagging_reactive_kvarh": float(
            row["Lagging_Current_Reactive.Power_kVarh"]
        ),
        "leading_reactive_kvarh": float(
            row["Leading_Current_Reactive_Power_kVarh"]
        ),
        "lagging_power_factor": float(
            row["Lagging_Current_Power_Factor"]
        ),
        "leading_power_factor": float(
            row["Leading_Current_Power_Factor"]
        ),
        "recorded_co2_tonnes": float(row["CO2(tCO2)"]),
        "load_type": str(row["Load_Type"]),
        "cursor": int(cursor),
        "source_mode": "HISTORICAL_REPLAY_DEMO",
        "is_live": False,
        "is_simulated": True,
        "measurement_interval": "15 minutes",
    }


def get_replay_window(history, cursor, window_size=96):
    """Return a lookback window ending at the selected replay cursor."""

    data = validate_telemetry_history(history)

    if window_size < 1:
        raise ValueError("window_size must be at least 1.")

    snapshot = get_replay_snapshot(data, cursor)

    start = max(0, int(cursor) - int(window_size) + 1)
    window = data.iloc[start:int(cursor) + 1].copy()

    return {
        "snapshot": snapshot,
        "window": window,
        "window_records": len(window),
        "source_mode": "HISTORICAL_REPLAY_DEMO",
        "is_live": False,
        "is_simulated": True,
    }


def advance_replay_cursor(cursor, total_records, step=1, loop=False):
    """Advance the replay position without silently exceeding history."""

    if total_records <= 0:
        raise ValueError("total_records must be positive.")

    if step < 1:
        raise ValueError("step must be positive.")

    next_cursor = int(cursor) + int(step)

    if loop:
        return next_cursor % int(total_records)

    return min(next_cursor, int(total_records) - 1)
