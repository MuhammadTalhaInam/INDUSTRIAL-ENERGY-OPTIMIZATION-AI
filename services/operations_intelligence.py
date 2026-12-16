"""Evidence-based operational screening and recommendations.

Thresholds are configurable screening values, not universal compliance limits.
Alerts indicate observations for investigation, not confirmed equipment faults.
"""

import numpy as np
import pandas as pd

from services.telemetry_engine import validate_telemetry_history


def build_operating_baseline(history):
    """Build descriptive thresholds from a validated historical baseline."""

    data = validate_telemetry_history(history)

    energy = data["Usage_kWh"].astype(float)

    reactive_total = (
        data["Lagging_Current_Reactive.Power_kVarh"].astype(float)
        + data["Leading_Current_Reactive_Power_kVarh"].astype(float)
    )

    reactive_ratio = reactive_total / energy.clip(lower=0.01)

    return {
        "records": int(len(data)),
        "energy_p95_kwh": float(energy.quantile(0.95)),
        "energy_p99_kwh": float(energy.quantile(0.99)),
        "reactive_ratio_p95": float(reactive_ratio.quantile(0.95)),
        "lagging_pf_p05": float(
            data["Lagging_Current_Power_Factor"].quantile(0.05)
        ),
        "baseline_start": data["timestamp"].iloc[0],
        "baseline_end": data["timestamp"].iloc[-1],
        "baseline_mode": "HISTORICAL_DESCRIPTIVE_BASELINE",
    }


def evaluate_operating_snapshot(
    snapshot,
    baseline,
    pf_warning_threshold=85.0,
    pf_critical_threshold=75.0,
):
    """Screen one operating snapshot against configurable thresholds."""

    required = [
        "energy_kwh",
        "lagging_power_factor",
        "lagging_reactive_kvarh",
        "leading_reactive_kvarh",
    ]

    missing = [key for key in required if key not in snapshot]
    if missing:
        raise ValueError(f"Snapshot fields missing: {missing}")

    if not (0 < pf_critical_threshold < pf_warning_threshold <= 100):
        raise ValueError("Power-factor thresholds are invalid.")

    energy = float(snapshot["energy_kwh"])
    lagging_pf = float(snapshot["lagging_power_factor"])
    reactive = (
        float(snapshot["lagging_reactive_kvarh"])
        + float(snapshot["leading_reactive_kvarh"])
    )
    reactive_ratio = reactive / max(energy, 0.01)

    if not np.isfinite([energy, lagging_pf, reactive]).all():
        raise ValueError("Snapshot contains invalid numerical values.")

    alerts = []

    # Energy consumption screening
    if energy >= baseline["energy_p99_kwh"]:
        alerts.append({
            "alert_id": "ENERGY_EXTREME",
            "severity": "CRITICAL",
            "metric": "Energy consumption",
            "observed": energy,
            "threshold": baseline["energy_p99_kwh"],
            "unit": "kWh per 15-minute interval",
            "title": "Exceptional energy consumption",
            "evidence": (
                "The observation is at or above the historical "
                "99th percentile."
            ),
            "recommendation": (
                "Review the operating schedule, production load, "
                "and major energy-consuming processes for this interval."
            ),
        })

    elif energy > baseline["energy_p95_kwh"]:
        alerts.append({
            "alert_id": "ENERGY_ELEVATED",
            "severity": "WARNING",
            "metric": "Energy consumption",
            "observed": energy,
            "threshold": baseline["energy_p95_kwh"],
            "unit": "kWh per 15-minute interval",
            "title": "Elevated energy consumption",
            "evidence": (
                "The observation exceeds the historical "
                "95th percentile."
            ),
            "recommendation": (
                "Compare this interval with production output, "
                "shift schedules, and historical high-load periods."
            ),
        })

    # Power factor screening
    if lagging_pf < pf_critical_threshold:
        alerts.append({
            "alert_id": "POWER_FACTOR_LOW_CRITICAL",
            "severity": "CRITICAL",
            "metric": "Lagging power factor",
            "observed": lagging_pf,
            "threshold": pf_critical_threshold,
            "unit": "%",
            "title": "Very low lagging power factor",
            "evidence": (
                "The measured value is below the configured "
                "critical screening threshold."
            ),
            "recommendation": (
                "Have a qualified electrical engineer inspect "
                "reactive loads and power-factor correction equipment. "
                "Do not switch compensation equipment automatically."
            ),
        })

    elif lagging_pf < pf_warning_threshold:
        alerts.append({
            "alert_id": "POWER_FACTOR_LOW",
            "severity": "WARNING",
            "metric": "Lagging power factor",
            "observed": lagging_pf,
            "threshold": pf_warning_threshold,
            "unit": "%",
            "title": "Power-factor review recommended",
            "evidence": (
                "The measured value is below the configured "
                "warning screening threshold."
            ),
            "recommendation": (
                "Review inductive loading, motor operating conditions, "
                "and the condition of power-factor correction equipment."
            ),
        })

    # Reactive energy intensity screening
    if reactive_ratio > baseline["reactive_ratio_p95"]:
        alerts.append({
            "alert_id": "REACTIVE_INTENSITY_HIGH",
            "severity": "WARNING",
            "metric": "Reactive-to-active energy ratio",
            "observed": reactive_ratio,
            "threshold": baseline["reactive_ratio_p95"],
            "unit": "ratio",
            "title": "Elevated reactive energy intensity",
            "evidence": (
                "The reactive-to-active energy ratio exceeds "
                "its historical 95th percentile."
            ),
            "recommendation": (
                "Inspect reactive demand trends and review "
                "power-factor correction settings with an engineer."
            ),
        })

    severity_rank = {"CRITICAL": 0, "WARNING": 1}
    alerts.sort(key=lambda item: severity_rank[item["severity"]])

    return {
        "status": (
            "REVIEW_REQUIRED" if alerts else "NO_THRESHOLD_BREACH"
        ),
        "alert_count": len(alerts),
        "critical_count": sum(
            a["severity"] == "CRITICAL" for a in alerts
        ),
        "warning_count": sum(
            a["severity"] == "WARNING" for a in alerts
        ),
        "alerts": alerts,
        "screening_configuration": {
            "energy_warning_basis": "Historical 95th percentile",
            "energy_critical_basis": "Historical 99th percentile",
            "power_factor_warning_percent": float(
                pf_warning_threshold
            ),
            "power_factor_critical_percent": float(
                pf_critical_threshold
            ),
            "reactive_intensity_basis": "Historical 95th percentile",
        },
        "limitations": [
            "This is operational screening, not fault diagnosis.",
            "Thresholds require plant-specific engineering validation.",
            "Historical replay is not live sensor monitoring.",
            "Recommendations are advisory and require human review.",
        ],
    }


def generate_operational_report(history, cursor):
    """Build a combined replay snapshot, baseline, and screening report."""

    from services.telemetry_engine import get_replay_snapshot

    data = validate_telemetry_history(history)
    baseline = build_operating_baseline(data)
    snapshot = get_replay_snapshot(data, cursor)
    screening = evaluate_operating_snapshot(snapshot, baseline)

    return {
        "snapshot": snapshot,
        "baseline": baseline,
        "screening": screening,
        "source_mode": "HISTORICAL_REPLAY_DEMO",
        "is_live": False,
        "is_simulated": True,
    }
