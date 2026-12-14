import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "energy_lag_0",
    "energy_lag_1",
    "energy_lag_2",
    "energy_lag_4",
    "energy_lag_96",
    "rolling_mean_1hour",
    "rolling_mean_24hour",
    "rolling_std_1hour",
    "Lagging_Current_Reactive.Power_kVarh_previous",
    "Leading_Current_Reactive_Power_kVarh_previous",
    "Lagging_Current_Power_Factor_previous",
    "Leading_Current_Power_Factor_previous",
    "hour",
    "day_of_week",
    "month",
    "is_weekend",
    "minute_of_day",
    "hour_sin",
    "hour_cos",
    "day_sin",
    "day_cos"
]

ELECTRICAL_COLUMNS = [
    "Lagging_Current_Reactive.Power_kVarh",
    "Leading_Current_Reactive_Power_kVarh",
    "Lagging_Current_Power_Factor",
    "Leading_Current_Power_Factor"
]

REQUIRED_COLUMNS = [
    "timestamp",
    "Usage_kWh",
    *ELECTRICAL_COLUMNS
]


def validate_history(history):
    if not isinstance(history, pd.DataFrame):
        raise TypeError("Historical input must be a pandas DataFrame.")

    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in history.columns
    ]

    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if len(history) < 96:
        raise ValueError(
            "At least 96 historical intervals are required."
        )

    data = history.copy()

    data["timestamp"] = pd.to_datetime(
        data["timestamp"], errors="coerce"
    )

    if data["timestamp"].isna().any():
        raise ValueError("Invalid timestamps detected.")

    data = data.sort_values("timestamp").reset_index(drop=True)

    if data["timestamp"].duplicated().any():
        raise ValueError("Duplicate timestamps detected.")

    differences = data["timestamp"].diff().dropna()

    if not (differences == pd.Timedelta(minutes=15)).all():
        raise ValueError(
            "History must contain continuous 15-minute intervals."
        )

    numeric_columns = [
        "Usage_kWh",
        *ELECTRICAL_COLUMNS
    ]

    for col in numeric_columns:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    if data[numeric_columns].isna().any().any():
        raise ValueError("Missing or non-numeric measurement values.")

    if not np.isfinite(data[numeric_columns].to_numpy()).all():
        raise ValueError("Infinite measurement values detected.")

    if (data["Usage_kWh"] < 0).any():
        raise ValueError("Negative energy consumption detected.")

    return data


def build_feature_matrix(history):
    data = validate_history(history)

    result = pd.DataFrame(index=data.index)

    usage = data["Usage_kWh"]

    result["energy_lag_0"] = usage
    result["energy_lag_1"] = usage.shift(1)
    result["energy_lag_2"] = usage.shift(2)
    result["energy_lag_4"] = usage.shift(4)
    result["energy_lag_96"] = usage.shift(96)

    result["rolling_mean_1hour"] = usage.rolling(4).mean()
    result["rolling_mean_24hour"] = usage.rolling(96).mean()
    result["rolling_std_1hour"] = usage.rolling(4).std()

    for col in ELECTRICAL_COLUMNS:
        result[f"{col}_previous"] = data[col]

    forecast_time = data["timestamp"] + pd.Timedelta(minutes=15)

    result["hour"] = forecast_time.dt.hour
    result["day_of_week"] = forecast_time.dt.dayofweek
    result["month"] = forecast_time.dt.month

    result["is_weekend"] = (
        forecast_time.dt.dayofweek >= 5
    ).astype(int)

    result["minute_of_day"] = (
        forecast_time.dt.hour * 60
        + forecast_time.dt.minute
    )

    result["hour_sin"] = np.sin(
        2 * np.pi * result["hour"] / 24
    )

    result["hour_cos"] = np.cos(
        2 * np.pi * result["hour"] / 24
    )

    result["day_sin"] = np.sin(
        2 * np.pi * result["day_of_week"] / 7
    )

    result["day_cos"] = np.cos(
        2 * np.pi * result["day_of_week"] / 7
    )

    result = result[FEATURE_COLUMNS]

    return result


def build_latest_features(history):
    matrix = build_feature_matrix(history)

    latest = matrix.iloc[[-1]].copy()

    if latest.isna().any().any():
        raise ValueError(
            "Latest feature row contains missing values."
        )

    return latest
