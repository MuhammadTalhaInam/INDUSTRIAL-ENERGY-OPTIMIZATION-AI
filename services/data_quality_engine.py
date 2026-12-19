
"""
Industrial Energy AI — Telemetry Data Quality Engine.

Provides non-destructive quality assessment for industrial telemetry.

This module:
- Does not modify the input DataFrame.
- Does not silently repair or interpolate measurements.
- Reports validation findings and sample affected rows.
- Supports the existing historical replay dataset and future adapters.

It does not establish sensor accuracy or certify industrial measurements.
"""

from __future__ import annotations

from typing import Any
import numpy as np
import pandas as pd


ENGINE_VERSION = "1.0.0"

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

DEFAULT_INTERVAL_MINUTES = 15

# Penalties are weighted rates, not equipment-fault probabilities.
QUALITY_WEIGHTS = {
    "missing_values": 30.0,
    "invalid_timestamps": 20.0,
    "duplicate_timestamps": 15.0,
    "invalid_numeric_values": 15.0,
    "negative_energy": 10.0,
    "power_factor_out_of_range": 5.0,
    "timestamp_gaps": 5.0,
}


def _safe_float(value: Any):
    try:
        value = float(value)
        return value if np.isfinite(value) else None
    except (TypeError, ValueError):
        return None


def _issue(
    code,
    severity,
    count,
    message,
    affected_rows=None,
):
    return {
        "code": str(code),
        "severity": str(severity),
        "count": int(count),
        "message": str(message),
        "sample_row_indices": list(affected_rows or [])[:10],
    }


def assess_telemetry_quality(
    history: pd.DataFrame,
    expected_interval_minutes: int = DEFAULT_INTERVAL_MINUTES,
    sample_limit: int = 10,
) -> dict:
    """
    Assess telemetry quality without modifying input data.

    Returns a JSON-compatible report.

    Missing columns are reported rather than causing an immediate failure.
    The report score is a weighted data-quality indicator, not a probability.
    """

    if not isinstance(history, pd.DataFrame):
        raise TypeError("history must be a pandas DataFrame.")

    if expected_interval_minutes <= 0:
        raise ValueError(
            "expected_interval_minutes must be positive."
        )

    if sample_limit < 1:
        raise ValueError("sample_limit must be positive.")

    data = history.copy(deep=True)

    total_rows = len(data)
    denominator = max(total_rows, 1)

    issues = []
    metrics = {}

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in data.columns
    ]

    if missing_columns:
        issues.append(_issue(
            "MISSING_REQUIRED_COLUMNS",
            "CRITICAL",
            len(missing_columns),
            "Required telemetry columns are absent.",
            missing_columns,
        ))

    if total_rows == 0:
        issues.append(_issue(
            "EMPTY_DATASET",
            "CRITICAL",
            1,
            "No telemetry records were supplied.",
        ))

        return {
            "engine": "Industrial Telemetry Data Quality Engine",
            "engine_version": ENGINE_VERSION,
            "assessment_status": "INVALID",
            "quality_score": 0.0,
            "quality_grade": "INVALID",
            "total_records": 0,
            "valid_records": 0,
            "issue_count": len(issues),
            "issues": issues,
            "metrics": {
                "missing_required_columns": missing_columns,
            },
            "configuration": {
                "expected_interval_minutes": int(
                    expected_interval_minutes
                ),
            },
            "disclaimer": (
                "Quality score is a rule-based data screening indicator, "
                "not a probability of sensor correctness."
            ),
        }

    # --------------------------------------------------------
    # Missing values
    # --------------------------------------------------------

    missing_counts = {}
    missing_cells = 0
    missing_row_indices = set()

    available_required = [
        col for col in REQUIRED_COLUMNS
        if col in data.columns
    ]

    for col in available_required:
        mask = data[col].isna()
        count = int(mask.sum())

        if count:
            missing_counts[col] = count
            missing_cells += count
            missing_row_indices.update(
                data.index[mask].tolist()
            )

    if missing_cells:
        issues.append(_issue(
            "MISSING_VALUES",
            "HIGH",
            missing_cells,
            "Missing values found in required telemetry fields.",
            list(missing_row_indices)[:sample_limit],
        ))

    # --------------------------------------------------------
    # Timestamp validation
    # --------------------------------------------------------

    invalid_timestamp_indices = []
    duplicate_timestamp_indices = []
    gap_count = 0
    irregular_interval_count = 0

    parsed_timestamps = None

    if "timestamp" in data.columns:
        parsed_timestamps = pd.to_datetime(
            data["timestamp"],
            errors="coerce",
        )

        invalid_mask = parsed_timestamps.isna()
        invalid_timestamp_indices = (
            data.index[invalid_mask].tolist()
        )

        if invalid_timestamp_indices:
            issues.append(_issue(
                "INVALID_TIMESTAMPS",
                "CRITICAL",
                len(invalid_timestamp_indices),
                "Unparseable or missing timestamps detected.",
                invalid_timestamp_indices[:sample_limit],
            ))

        valid_timestamps = parsed_timestamps.dropna()

        duplicate_mask = valid_timestamps.duplicated(
            keep="first"
        )

        duplicate_timestamp_indices = (
            valid_timestamps.index[duplicate_mask].tolist()
        )

        if duplicate_timestamp_indices:
            issues.append(_issue(
                "DUPLICATE_TIMESTAMPS",
                "HIGH",
                len(duplicate_timestamp_indices),
                "Repeated timestamps detected.",
                duplicate_timestamp_indices[:sample_limit],
            ))

        ordered = valid_timestamps.sort_values()
        differences = ordered.diff().dropna()

        expected = pd.Timedelta(
            minutes=expected_interval_minutes
        )

        if len(differences):
            irregular_mask = differences <= pd.Timedelta(0)
            irregular_interval_count = int(
                irregular_mask.sum()
            )

            if irregular_interval_count:
                issues.append(_issue(
                    "NON_INCREASING_TIMESTAMPS",
                    "HIGH",
                    irregular_interval_count,
                    "Timestamp ordering contains non-increasing intervals.",
                ))

            gap_mask = differences > expected
            gap_count = int(gap_mask.sum())

            missing_intervals = 0
            for difference in differences[gap_mask]:
                ratio = difference / expected
                if ratio >= 2 and float(ratio).is_integer():
                    missing_intervals += int(ratio) - 1
                else:
                    missing_intervals += 1

            if gap_count:
                issues.append(_issue(
                    "TIMESTAMP_GAPS",
                    "MEDIUM",
                    missing_intervals,
                    (
                        "Expected sampling intervals are missing "
                        "or larger-than-expected gaps exist."
                    ),
                ))

            off_grid = (
                (differences % expected) != pd.Timedelta(0)
            )

            off_grid_count = int(off_grid.sum())

            if off_grid_count:
                issues.append(_issue(
                    "IRREGULAR_INTERVALS",
                    "MEDIUM",
                    off_grid_count,
                    "Some timestamp intervals do not align to the expected cadence.",
                ))

    # --------------------------------------------------------
    # Numeric validation
    # --------------------------------------------------------

    invalid_numeric_counts = {}
    negative_energy_indices = []
    negative_co2_indices = []
    power_factor_indices = []

    numeric_invalid_total = 0

    for col in NUMERIC_COLUMNS:
        if col not in data.columns:
            continue

        converted = pd.to_numeric(
            data[col],
            errors="coerce",
        )

        invalid_mask = (
            converted.isna()
            | ~np.isfinite(
                converted.fillna(0).to_numpy(dtype=float)
            )
        )

        count = int(invalid_mask.sum())

        if count:
            invalid_numeric_counts[col] = count
            numeric_invalid_total += count

            issues.append(_issue(
                "INVALID_NUMERIC_FIELD",
                "HIGH",
                count,
                f"Missing, non-numeric or non-finite values in {col}.",
                data.index[invalid_mask].tolist()[:sample_limit],
            ))

        if col == "Usage_kWh":
            negative = converted < 0
            negative_energy_indices = (
                data.index[negative.fillna(False)].tolist()
            )

        elif col == "CO2(tCO2)":
            negative = converted < 0
            negative_co2_indices = (
                data.index[negative.fillna(False)].tolist()
            )

        elif "Power_Factor" in col:
            invalid_pf = (
                (converted < 0) | (converted > 100)
            )
            power_factor_indices.extend(
                data.index[invalid_pf.fillna(False)].tolist()
            )

    if negative_energy_indices:
        issues.append(_issue(
            "NEGATIVE_ENERGY",
            "CRITICAL",
            len(negative_energy_indices),
            "Negative energy consumption values detected.",
            negative_energy_indices[:sample_limit],
        ))

    if negative_co2_indices:
        issues.append(_issue(
            "NEGATIVE_RECORDED_CO2",
            "HIGH",
            len(negative_co2_indices),
            "Negative recorded CO2 values detected.",
            negative_co2_indices[:sample_limit],
        ))

    if power_factor_indices:
        issues.append(_issue(
            "POWER_FACTOR_OUT_OF_RANGE",
            "HIGH",
            len(power_factor_indices),
            "Power factor readings must be between 0 and 100.",
            power_factor_indices[:sample_limit],
        ))

    # --------------------------------------------------------
    # Weighted quality score
    # --------------------------------------------------------

    missing_rate = missing_cells / (
        denominator * max(len(available_required), 1)
    )

    invalid_timestamp_rate = (
        len(invalid_timestamp_indices) / denominator
    )

    duplicate_rate = (
        len(duplicate_timestamp_indices) / denominator
    )

    invalid_numeric_rate = (
        numeric_invalid_total / (
            denominator * max(
                sum(col in data.columns for col in NUMERIC_COLUMNS),
                1,
            )
        )
    )

    negative_energy_rate = (
        len(negative_energy_indices) / denominator
    )

    pf_rate = (
        len(set(power_factor_indices)) / denominator
    )

    gap_rate = min(
        1.0,
        gap_count / denominator
    )

    rates = {
        "missing_values": missing_rate,
        "invalid_timestamps": invalid_timestamp_rate,
        "duplicate_timestamps": duplicate_rate,
        "invalid_numeric_values": invalid_numeric_rate,
        "negative_energy": negative_energy_rate,
        "power_factor_out_of_range": pf_rate,
        "timestamp_gaps": gap_rate,
    }

    penalty = sum(
        QUALITY_WEIGHTS[name] * min(rate, 1.0)
        for name, rate in rates.items()
    )

    # Missing required columns make the dataset structurally invalid.
    if missing_columns:
        score = 0.0
    else:
        score = round(max(0.0, 100.0 - penalty), 2)

    if score >= 98:
        grade = "EXCELLENT"
    elif score >= 95:
        grade = "GOOD"
    elif score >= 85:
        grade = "FAIR"
    elif score >= 70:
        grade = "POOR"
    else:
        grade = "CRITICAL"

    critical_codes = {
        "MISSING_REQUIRED_COLUMNS",
        "EMPTY_DATASET",
        "INVALID_TIMESTAMPS",
        "NEGATIVE_ENERGY",
    }

    has_critical = any(
        item["code"] in critical_codes and item["count"] > 0
        for item in issues
    )

    assessment_status = (
        "REVIEW_REQUIRED" if issues else "PASS"
    )

    metrics = {
        "missing_values_by_column": missing_counts,
        "missing_cells": int(missing_cells),
        "invalid_numeric_values_by_column": invalid_numeric_counts,
        "invalid_numeric_total": int(numeric_invalid_total),
        "invalid_timestamps": len(invalid_timestamp_indices),
        "duplicate_timestamps": len(duplicate_timestamp_indices),
        "timestamp_gap_events": int(gap_count),
        "estimated_missing_intervals": int(
            sum(
                max(
                    int(difference / pd.Timedelta(
                        minutes=expected_interval_minutes
                    )) - 1, 1
                )
                for difference in (
                    parsed_timestamps.dropna()
                    .sort_values()
                    .diff()
                    .dropna()
                    if parsed_timestamps is not None
                    else []
                )
                if difference > pd.Timedelta(
                    minutes=expected_interval_minutes
                )
            )
        ),
        "irregular_timestamp_intervals": int(
            irregular_interval_count
        ),
        "negative_energy_records": len(negative_energy_indices),
        "negative_co2_records": len(negative_co2_indices),
        "power_factor_out_of_range_records": len(
            set(power_factor_indices)
        ),
        "has_critical_findings": bool(has_critical),
        "weighted_penalty_rates": {
            key: round(value, 6)
            for key, value in rates.items()
        },
    }

    return {
        "engine": "Industrial Telemetry Data Quality Engine",
        "engine_version": ENGINE_VERSION,
        "assessment_status": assessment_status,
        "quality_score": score,
        "quality_grade": grade,
        "total_records": int(total_rows),
        "valid_records_estimate": int(
            max(0, total_rows - len(set(
                invalid_timestamp_indices
                + duplicate_timestamp_indices
                + negative_energy_indices
            )))
        ),
        "issue_count": len(issues),
        "issues": issues,
        "metrics": metrics,
        "configuration": {
            "expected_interval_minutes": int(
                expected_interval_minutes
            ),
            "score_type": "Weighted rule-based quality indicator",
            "input_modified": False,
            "automatic_repair": False,
        },
        "disclaimer": (
            "This score measures rule-based data quality only. "
            "It does not verify sensor calibration, measurement accuracy, "
            "equipment condition, or actual plant safety."
        ),
    }


def get_quality_summary(report: dict) -> dict:
    """Return a compact dashboard-friendly summary."""

    if not isinstance(report, dict):
        raise TypeError("report must be a dictionary.")

    return {
        "quality_score": report.get("quality_score", 0.0),
        "quality_grade": report.get("quality_grade", "UNKNOWN"),
        "assessment_status": report.get(
            "assessment_status", "UNKNOWN"
        ),
        "total_records": report.get("total_records", 0),
        "issue_count": report.get("issue_count", 0),
        "critical_findings": sum(
            1 for item in report.get("issues", [])
            if item.get("severity") == "CRITICAL"
        ),
        "engine_version": report.get(
            "engine_version", ENGINE_VERSION
        ),
    }
