
import os
import joblib
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


DATA_FILE = "ml-service/data/workload_metrics.csv"
MODEL_DIR = "ml-service/models"
MODEL_FILE = os.path.join(MODEL_DIR, "workload_forecaster.joblib")

TARGET = "api_requests_per_second"

FEATURES = [
    "requests_lag_1",
    "requests_lag_2",
    "requests_lag_4",
    "cpu_lag_1",
    "cpu_lag_2",
]


def main():
    df = pd.read_csv(DATA_FILE)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"], utc=True
    )

    df = df.sort_values("timestamp").reset_index(drop=True)

    # Predict request rate approximately 60 seconds ahead.
    df["target"] = df[TARGET].shift(-4)

    df["requests_lag_1"] = df[TARGET].shift(1)
    df["requests_lag_2"] = df[TARGET].shift(2)
    df["requests_lag_4"] = df[TARGET].shift(4)

    df["cpu_lag_1"] = df["api_cpu_cores"].shift(1)
    df["cpu_lag_2"] = df["api_cpu_cores"].shift(2)

    df = df.dropna().reset_index(drop=True)

    X = df[FEATURES]
    y = df["target"]

    split = int(len(df) * 0.8)

    X_train = X.iloc[:split]
    X_test = X.iloc[split:]

    y_train = y.iloc[:split]
    y_test = y.iloc[split:]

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
    rmse = mean_squared_error(
        y_test, predictions
    ) ** 0.5
    r2 = r2_score(y_test, predictions)

    baseline = X_test["requests_lag_1"]

    baseline_mae = mean_absolute_error(
        y_test, baseline
    )

    print("\nSample prediction comparison:")

    comparison = pd.DataFrame({
    	"Actual": y_test.values,
    	"Predicted": predictions,
    	"Baseline": baseline.values,
    })

    print(comparison.head(15).round(4).to_string(index=False))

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

    print("\nModel training completed!")
    print(f"Training samples: {len(X_train)}")
    print(f"Testing samples: {len(X_test)}")
    print(f"Model MAE: {mae:.6f}")
    print(f"Model RMSE: {rmse:.6f}")
    print(f"Model R2: {r2:.6f}")
    print(f"Baseline MAE: {baseline_mae:.6f}")
    print(f"Saved model: {MODEL_FILE}")


if __name__ == "__main__":
    main()
