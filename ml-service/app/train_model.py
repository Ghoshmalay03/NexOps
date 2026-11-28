
import os
import joblib
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

DATA_FILE = "ml-service/data/workload_metrics_clean.csv"
MODEL_DIR = "ml-service/models"
MODEL_FILE = os.path.join(MODEL_DIR, "workload_forecaster_v3.joblib")

TARGET = "api_requests_per_second"
MAX_GAP_SECONDS = 30

FEATURES = [
    "requests_lag_1",
    "requests_lag_2",
    "requests_lag_4",
    "requests_rolling_mean",
    "requests_change",
    "cpu_lag_1",
    "cpu_lag_2",
    "cpu_rolling_mean",
    "cpu_change",
]


def main():
    df = pd.read_csv(DATA_FILE)

    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = (
        df.sort_values("timestamp")
        .drop_duplicates(subset="timestamp", keep="last")
        .reset_index(drop=True)
    )

    # Identify separate continuous time-series segments.
    gaps = df["timestamp"].diff().dt.total_seconds()
    df["segment"] = (gaps > MAX_GAP_SECONDS).cumsum()

    segments = []

    for _, segment in df.groupby("segment"):
        segment = segment.copy()

        # Predict four 15-second intervals ahead.
        segment["target"] = segment[TARGET].shift(-4)

        segment["requests_lag_1"] = segment[TARGET].shift(1)
        segment["requests_lag_2"] = segment[TARGET].shift(2)
        segment["requests_lag_4"] = segment[TARGET].shift(4)

        segment["requests_rolling_mean"] = (
            segment[TARGET].shift(1).rolling(4).mean()
        )

        segment["requests_change"] = (
            segment[TARGET].shift(1)
            - segment[TARGET].shift(2)
        )

        segment["cpu_lag_1"] = segment["api_cpu_cores"].shift(1)
        segment["cpu_lag_2"] = segment["api_cpu_cores"].shift(2)

        segment["cpu_rolling_mean"] = (
            segment["api_cpu_cores"].shift(1).rolling(4).mean()
        )

        segment["cpu_change"] = (
            segment["api_cpu_cores"].shift(1)
            - segment["api_cpu_cores"].shift(2)
        )

        segment = segment.dropna().copy()
        segments.append(segment)

    data = pd.concat(segments).reset_index(drop=True)

    # Chronological 80/20 split within each segment.
    train_parts = []
    test_parts = []

    for _, segment in data.groupby("segment"):
        if len(segment) < 10:
            continue

        split = int(len(segment) * 0.8)

        if split < 1 or split >= len(segment):
            continue

        train_parts.append(segment.iloc[:split])
        test_parts.append(segment.iloc[split:])

    if not train_parts or not test_parts:
        raise ValueError("Not enough continuous data for training and testing.")

    train = pd.concat(train_parts).sort_values("timestamp")
    test = pd.concat(test_parts).sort_values("timestamp")

    X_train = train[FEATURES]
    y_train = train["target"]

    X_test = test[FEATURES]
    y_test = test["target"]

    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=8,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=2,
    )

    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)
    rmse = mean_squared_error(y_test, predictions) ** 0.5
    r2 = r2_score(y_test, predictions)

    baseline = X_test["requests_lag_1"]
    baseline_mae = mean_absolute_error(y_test, baseline)

    os.makedirs(MODEL_DIR, exist_ok=True)

    joblib.dump(
        {
            "model": model,
            "features": FEATURES,
            "target": TARGET,
            "forecast_horizon_seconds": 60,
        },
        MODEL_FILE,
    )

    comparison = pd.DataFrame({
        "Actual": y_test.values,
        "Predicted": predictions,
        "Baseline": baseline.values,
    })

    print("\nMODEL VERSION 3 TRAINING COMPLETED")
    print("----------------------------------")
    print(f"Continuous segments: {len(segments)}")
    print(f"Training samples: {len(X_train)}")
    print(f"Testing samples: {len(X_test)}")
    print(f"Model MAE: {mae:.6f}")
    print(f"Model RMSE: {rmse:.6f}")
    print(f"Model R2: {r2:.6f}")
    print(f"Baseline MAE: {baseline_mae:.6f}")

    print("\nSample prediction comparison:")
    print(comparison.head(15).round(4).to_string(index=False))

    print(f"\nSaved model: {MODEL_FILE}")


if __name__ == "__main__":
    main()
