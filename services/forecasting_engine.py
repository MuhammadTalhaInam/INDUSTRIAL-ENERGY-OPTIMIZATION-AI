import joblib
import numpy as np
import pandas as pd

from pathlib import Path

from services.feature_engineering import (
    FEATURE_COLUMNS,
    build_latest_features,
    validate_history
)


class IndustrialForecastingEngine:

    def __init__(self, model_path):

        self.model_path = Path(model_path)

        if not self.model_path.exists():
            raise FileNotFoundError(self.model_path)

        self.artifact = joblib.load(self.model_path)

        if not isinstance(self.artifact, dict):
            raise TypeError("Invalid model package.")

        if "model" not in self.artifact:
            raise KeyError("Model object missing from package.")

        self.model = self.artifact["model"]
        self.feature_columns = self.artifact["feature_columns"]

        if self.feature_columns != FEATURE_COLUMNS:
            raise ValueError(
                "Model feature schema does not match feature service."
            )

        if not hasattr(self.model, "predict"):
            raise TypeError("Loaded model does not support prediction.")

        self.model_name = self.artifact.get(
            "model_name", "Unknown Model"
        )

        self.prediction_horizon = self.artifact.get(
            "prediction_horizon", "Next 15-minute interval"
        )

        self.metrics = self.artifact.get("metrics", {})

    def predict_next(self, history):

        data = validate_history(history)

        features = build_latest_features(data)

        prediction = float(
            self.model.predict(features[self.feature_columns])[0]
        )

        if not np.isfinite(prediction):
            raise ValueError("Model returned an invalid prediction.")

        if prediction < 0:
            prediction = 0.0

        last_timestamp = data["timestamp"].iloc[-1]

        forecast_timestamp = (
            last_timestamp + pd.Timedelta(minutes=15)
        )

        return {
            "forecast_timestamp": forecast_timestamp,
            "predicted_usage_kwh": prediction,
            "model_name": self.model_name,
            "prediction_horizon": self.prediction_horizon,
            "features": features.copy()
        }
