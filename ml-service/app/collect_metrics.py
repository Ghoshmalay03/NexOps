
import os
import time
import requests
import pandas as pd

PROMETHEUS_URL = os.getenv(
    "PROMETHEUS_URL", "http://localhost:9090"
)

DATA_DIR = "ml-service/data"
OUTPUT_FILE = os.path.join(DATA_DIR, "workload_metrics.csv")

QUERIES = {
    "api_requests_per_second": (
        "sum(rate(api_requests_total[1m]))"
    ),
    "api_cpu_cores": (
        'sum(rate(container_cpu_usage_seconds_total'
        '{namespace="default",pod=~"api-deployment-.*",'
        'container!="",container!="POD"}[1m]))'
    ),
}


def fetch_metric(name, query, minutes=30, step="15s"):
    end = int(time.time())
    start = end - minutes * 60

    response = requests.get(
        f"{PROMETHEUS_URL}/api/v1/query_range",
        params={
            "query": query,
            "start": start,
            "end": end,
            "step": step,
        },
        timeout=30,
    )
    response.raise_for_status()

    result = response.json()

    if result.get("status") != "success":
        raise RuntimeError(f"Prometheus query failed: {result}")

    rows = []

    for series in result["data"]["result"]:
        for timestamp, value in series["values"]:
            rows.append({
                "timestamp": float(timestamp),
                name: float(value),
            })

    return pd.DataFrame(rows)



def main():
    metrics = None

    for name, query in QUERIES.items():
        print(f"Collecting {name}...")

        df = fetch_metric(name, query)

        if df.empty:
            print(f"WARNING: No data returned for {name}")
            continue

        if metrics is None:
            metrics = df
        else:
            metrics = pd.merge_asof(
                metrics.sort_values("timestamp"),
                df.sort_values("timestamp"),
                on="timestamp",
                direction="nearest",
                tolerance=8
            )

    if metrics is None or metrics.empty:
        print("No complete Prometheus metrics available.")
        return

    initial_count = len(metrics)

    metrics = metrics.replace(
        [float("inf"), float("-inf")],
        float("nan")
    )

    metrics = metrics.dropna(
        subset=[
            "timestamp",
            "api_requests_per_second",
            "api_cpu_cores",
        ]
    )

    skipped = initial_count - len(metrics)

    metrics["timestamp"] = pd.to_datetime(
        metrics["timestamp"],
        unit="s",
        utc=True
    )

    os.makedirs(DATA_DIR, exist_ok=True)

    if os.path.exists(OUTPUT_FILE):
        previous = pd.read_csv(OUTPUT_FILE)

        previous["timestamp"] = pd.to_datetime(
            previous["timestamp"],
            utc=True
        )

        metrics = pd.concat(
            [previous, metrics],
            ignore_index=True
        )

    metrics = (
        metrics.sort_values("timestamp")
        .drop_duplicates(
            subset=["timestamp"],
            keep="last"
        )
    )

    metrics = metrics.dropna(
        subset=[
            "api_requests_per_second",
            "api_cpu_cores",
        ]
    )

    metrics.to_csv(OUTPUT_FILE, index=False)

    print("\nMETRIC COLLECTION COMPLETED")
    print("---------------------------")
    print(f"New incomplete samples skipped: {skipped}")
    print(f"Total valid historical samples: {len(metrics)}")
    print(f"Saved to: {OUTPUT_FILE}")
    print("\nLatest observations:")
    print(metrics.tail())


if __name__ == "__main__":
    main()
