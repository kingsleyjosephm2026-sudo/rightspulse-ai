"""Train and save all RightsPulse model artefacts from the project database."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "rightspulse.db"
MODELS = ROOT / "models"


def save_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def train_forecasting() -> dict:
    out = MODELS / "forecasting" / "model"
    out.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as con:
        frame = pd.read_sql_query(
            "SELECT month,revenue,streams FROM gold_monthly_revenue ORDER BY month", con
        )
    frame["period"] = np.arange(len(frame))
    X = frame[["period"]]
    y = frame["revenue"]
    split = max(8, len(frame) - 6)
    model = LinearRegression().fit(X.iloc[:split], y.iloc[:split])
    predicted = model.predict(X.iloc[split:])
    mae = mean_absolute_error(y.iloc[split:], predicted)
    rmse = float(np.sqrt(mean_squared_error(y.iloc[split:], predicted)))
    mape = float(np.mean(np.abs((y.iloc[split:].to_numpy() - predicted) /
                                np.clip(y.iloc[split:].to_numpy(), 1, None))) * 100)
    joblib.dump(model, out / "linear_forecaster.joblib")
    metrics = {"mae": mae, "rmse": rmse, "mape_percent": mape,
               "backtest_months": len(y) - split, "model": "LinearRegression"}
    save_json(MODELS / "forecasting" / "metrics.json", metrics)
    save_json(MODELS / "forecasting" / "model_metadata.json", {
        "model_type": "Monthly revenue linear trend",
        "training_rows": split,
        "features": ["period"],
        "target": "reported_revenue",
        "intercept": float(model.intercept_),
        "coefficient": float(model.coef_[0]),
        "limitations": "Synthetic baseline; trend only; no seasonality or external drivers",
    })
    return metrics


def train_anomaly() -> dict:
    out = MODELS / "anomaly_detection" / "model"
    out.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as con:
        frame = pd.read_sql_query(
            "SELECT month,revenue,streams FROM gold_monthly_revenue ORDER BY month", con
        )
    X = frame[["revenue", "streams"]].to_numpy()
    model = IsolationForest(n_estimators=100, contamination=0.15, random_state=2026)
    model.fit(X)
    labels = model.predict(X)
    detected = int((labels == -1).sum())
    joblib.dump(model, out / "isolation_forest.joblib")
    metrics = {"detected_anomalies": detected, "total_rows": len(X),
               "contamination": 0.15, "model": "IsolationForest"}
    save_json(MODELS / "anomaly_detection" / "metrics.json", metrics)
    save_json(MODELS / "anomaly_detection" / "model_metadata.json", {
        "model_type": "IsolationForest",
        "features": ["revenue", "streams"],
        "contamination": 0.15,
        "limitations": "Monthly aggregates are a limited anomaly signal and require human review",
    })
    return metrics


def train_artist_performance() -> dict:
    out = MODELS / "artist_performance" / "model"
    out.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as con:
        frame = pd.read_sql_query(
            "SELECT artist_name,revenue,streams FROM gold_artist_performance", con
        )
    median_revenue = frame["revenue"].median()
    frame["high_performance"] = (frame["revenue"] >= median_revenue).astype(int)
    X = frame[["revenue", "streams"]]
    y = frame["high_performance"]
    pipeline = Pipeline([
        ("scale", StandardScaler()),
        ("model", RandomForestClassifier(n_estimators=100, random_state=2026)),
    ])
    pipeline.fit(X, y)
    accuracy = float(pipeline.score(X, y))
    joblib.dump(pipeline, out / "artist_classifier.joblib")
    metrics = {"training_accuracy": accuracy, "row_count": len(frame),
               "class_threshold_revenue": float(median_revenue),
               "model": "RandomForestClassifier"}
    save_json(MODELS / "artist_performance" / "metrics.json", metrics)
    save_json(MODELS / "artist_performance" / "model_metadata.json", {
        "model_type": "Artist performance classifier",
        "features": ["revenue", "streams"],
        "target": "high_performance",
        "class_definition": "Revenue at or above the synthetic artist revenue median",
        "limitation": "Training accuracy only; held-out evidence is required before operational use",
    })
    return metrics


def main() -> dict:
    for directory in ("forecasting", "anomaly_detection", "artist_performance"):
        (MODELS / directory).mkdir(parents=True, exist_ok=True)
    result = {
        "forecasting": train_forecasting(),
        "anomaly_detection": train_anomaly(),
        "artist_performance": train_artist_performance(),
    }
    save_json(MODELS / "model_evaluation.json", result)
    print(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    main()
