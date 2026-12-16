
"""
Industrial Energy AI — Engineering Recommendation Engine

Converts operational observations and advisory alerts into
transparent, evidence-backed engineering recommendations.

This module does not control equipment or guarantee savings.
"""

from datetime import datetime, timezone
import hashlib
import json


ENGINE_VERSION = "1.0.0"


def _number(value):
    try:
        if value is None:
            return None
        result = float(value)
        if result != result or result in (float("inf"), float("-inf")):
            return None
        return result
    except (TypeError, ValueError):
        return None


def _first(mapping, keys):
    if not isinstance(mapping, dict):
        return None
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


def _normalise_alert_code(alert):
    raw = _first(alert, ("code", "alert_code", "rule_id", "type", "id"))
    if raw is None:
        return "GENERAL_OPERATIONAL_ALERT"
    return str(raw).strip().upper()


def _recommendation(
    code,
    title,
    priority,
    trigger,
    evidence,
    actions,
    verification,
    benefit,
    limitations,
):
    identity = hashlib.sha256(
        f"{code}|{title}".encode("utf-8")
    ).hexdigest()[:16]

    return {
        "recommendation_id": f"REC-{identity}",
        "code": code,
        "title": title,
        "priority": priority,
        "status": "ADVISORY",
        "trigger": trigger,
        "evidence": evidence,
        "recommended_actions": actions,
        "verification_steps": verification,
        "expected_operational_benefit": benefit,
        "limitations": limitations,
        "source_mode": "HISTORICAL_REPLAY_OR_SUPPLIED_OBSERVATION",
        "equipment_control_enabled": False,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "engine_version": ENGINE_VERSION,
    }


def build_recommendations(observation=None, baseline=None, alerts=None):
    """
    Parameters
    ----------
    observation : dict
        Current or replayed operating snapshot.
    baseline : dict
        Historical baseline statistics.
    alerts : list[dict]
        Advisory alert records.

    Returns
    -------
    dict
        Recommendations, summary and source metadata.
    """

    observation = observation if isinstance(observation, dict) else {}
    baseline = baseline if isinstance(baseline, dict) else {}
    alerts = alerts if isinstance(alerts, list) else []

    recommendations = []
    seen = set()

    def add(item):
        if item["code"] not in seen:
            recommendations.append(item)
            seen.add(item["code"])

    energy = _number(_first(
        observation, ("energy_kwh", "Usage_kWh", "usage_kwh", "energy")
    ))
    energy_p95 = _number(_first(
        baseline, ("energy_p95", "p95_energy", "energy_p95_kwh")
    ))
    energy_p99 = _number(_first(
        baseline, ("energy_p99", "p99_energy", "energy_p99_kwh")
    ))

    power_factor = _number(_first(
        observation, (
            "lagging_power_factor",
            "Lagging_Current_Power_Factor",
            "power_factor",
        )
    ))

    reactive_ratio = _number(_first(
        observation, ("reactive_ratio", "reactive_intensity")
    ))

    # Evidence-based energy recommendation
    high_energy_alert = any(
        _normalise_alert_code(a) in {
            "ENERGY_EXTREME", "ENERGY_HIGH", "HIGH_ENERGY"
        }
        for a in alerts if isinstance(a, dict)
    )

    energy_extreme = (
        energy is not None and energy_p99 is not None
        and energy > energy_p99
    )
    energy_high = (
        energy is not None and energy_p95 is not None
        and energy > energy_p95
    )

    if high_energy_alert or energy_extreme or energy_high:
        evidence = {
            "observed_energy_kwh": energy,
            "historical_p95_kwh": energy_p95,
            "historical_p99_kwh": energy_p99,
            "alert_present": high_energy_alert,
        }

        add(_recommendation(
            code="REVIEW_HIGH_ENERGY_CONSUMPTION",
            title="Investigate unusually high energy consumption",
            priority="CRITICAL" if high_energy_alert or energy_extreme
                     else "HIGH",
            trigger="Energy alert or observation above historical baseline.",
            evidence=evidence,
            actions=[
                "Compare the interval with the production schedule and output.",
                "Check whether major equipment was operating simultaneously.",
                "Review idle running, compressed-air leaks and avoidable loads.",
                "Confirm meter readings and the observation timestamp.",
            ],
            verification=[
                "Compare energy per production unit before and after review.",
                "Check whether similar high-consumption intervals recur.",
                "Recalculate the baseline using validated operating periods.",
            ],
            benefit="Identify potential sources of avoidable energy consumption.",
            limitations=[
                "A high reading does not independently establish its cause.",
                "Production volume and operating conditions are not inferred.",
                "No energy savings are guaranteed.",
            ],
        ))

    # Power factor recommendation
    low_pf_alert = any(
        _normalise_alert_code(a) in {
            "POWER_FACTOR_LOW_CRITICAL",
            "POWER_FACTOR_LOW",
            "LOW_POWER_FACTOR",
        }
        for a in alerts if isinstance(a, dict)
    )

    if low_pf_alert or (power_factor is not None and power_factor < 85):
        add(_recommendation(
            code="REVIEW_POWER_FACTOR",
            title="Investigate low lagging power factor",
            priority="CRITICAL" if low_pf_alert or (
                power_factor is not None and power_factor < 75
            ) else "HIGH",
            trigger="Low power-factor observation or advisory alert.",
            evidence={
                "observed_lagging_power_factor": power_factor,
                "screening_threshold": 85,
                "critical_screening_threshold": 75,
            },
            actions=[
                "Verify power-factor readings using the plant's calibrated meter.",
                "Review motor loading and lightly loaded equipment.",
                "Inspect existing capacitor-bank operation and protection.",
                "Ask a qualified electrical engineer to assess correction needs.",
            ],
            verification=[
                "Compare power factor across representative operating shifts.",
                "Check voltage, current and reactive-power readings.",
                "Verify any correction against equipment and utility requirements.",
            ],
            benefit="Help identify conditions that may increase reactive demand.",
            limitations=[
                "Thresholds are configurable screening values, not universal limits.",
                "Capacitor sizing or switching instructions are not generated.",
                "No electrical equipment should be modified solely from this alert.",
            ],
        ))

    # Reactive intensity recommendation
    reactive_alert = any(
        "REACTIVE" in _normalise_alert_code(a)
        for a in alerts if isinstance(a, dict)
    )

    reactive_p95 = _number(_first(
        baseline, ("reactive_ratio_p95", "reactive_p95", "ratio_p95")
    ))

    reactive_high = (
        reactive_ratio is not None and reactive_p95 is not None
        and reactive_ratio > reactive_p95
    )

    if reactive_alert or reactive_high:
        add(_recommendation(
            code="REVIEW_REACTIVE_POWER_INTENSITY",
            title="Review elevated reactive-power intensity",
            priority="HIGH",
            trigger="Reactive-power advisory alert or ratio above historical P95.",
            evidence={
                "observed_reactive_ratio": reactive_ratio,
                "historical_reactive_ratio_p95": reactive_p95,
                "alert_present": reactive_alert,
            },
            actions=[
                "Check reactive-power trends against active energy consumption.",
                "Review motor and inductive-load operating patterns.",
                "Validate current and power-factor sensor readings.",
            ],
            verification=[
                "Compare reactive intensity across similar production periods.",
                "Confirm whether the pattern persists after operating changes.",
            ],
            benefit="Identify periods with unusually high reactive-power intensity.",
            limitations=[
                "The ratio is a screening indicator, not a diagnosis.",
                "The underlying equipment cause requires plant-level investigation.",
            ],
        ))

    # Generic alerts: never silently discard an alert we cannot classify.
    for alert in alerts:
        if not isinstance(alert, dict):
            continue

        code = _normalise_alert_code(alert)
        known = (
            code in {
                "ENERGY_EXTREME", "ENERGY_HIGH", "HIGH_ENERGY",
                "POWER_FACTOR_LOW_CRITICAL", "POWER_FACTOR_LOW",
                "LOW_POWER_FACTOR",
            }
            or "REACTIVE" in code
        )

        if known:
            continue

        add(_recommendation(
            code=f"REVIEW_{code[:70]}",
            title="Investigate operational advisory alert",
            priority=str(_first(alert, ("severity", "priority")) or "REVIEW")
                     .upper(),
            trigger="An operational alert was supplied to the recommendation engine.",
            evidence={
                "alert_code": code,
                "alert_message": _first(
                    alert, ("message", "title", "description")
                ),
                "alert_severity": _first(alert, ("severity", "priority")),
            },
            actions=[
                "Review the original alert and its supporting measurements.",
                "Confirm the observation against a trusted plant instrument.",
                "Escalate to the responsible engineer if the condition persists.",
            ],
            verification=[
                "Record the investigation outcome.",
                "Confirm whether the alert condition is still present.",
            ],
            benefit="Ensure unclassified operational alerts receive human review.",
            limitations=[
                "The engine does not infer an unobserved equipment fault.",
                "The alert requires review by a qualified person.",
            ],
        ))

    priority_order = {
        "CRITICAL": 0,
        "HIGH": 1,
        "MEDIUM": 2,
        "LOW": 3,
        "REVIEW": 4,
    }

    recommendations.sort(
        key=lambda item: priority_order.get(item["priority"], 5)
    )

    counts = {}
    for item in recommendations:
        counts[item["priority"]] = counts.get(item["priority"], 0) + 1

    return {
        "engine_version": ENGINE_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "recommendation_count": len(recommendations),
        "priority_summary": counts,
        "recommendations": recommendations,
        "source_metadata": {
            "source_mode": "HISTORICAL_REPLAY_OR_SUPPLIED_OBSERVATION",
            "is_live": False,
            "is_simulated": True,
            "equipment_control_enabled": False,
        },
        "disclaimer": (
            "Advisory decision support only. Recommendations require "
            "verification by qualified plant personnel."
        ),
    }
