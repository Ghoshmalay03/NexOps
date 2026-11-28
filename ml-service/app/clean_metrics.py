
import pandas as pd

INPUT_FILE = "ml-service/data/workload_metrics.csv"
OUTPUT_FILE = "ml-service/data/workload_metrics_clean.csv"

RESAMPLE_INTERVAL = "15s"
MAX_GAP_SECONDS = 30


def main():
    df = pd.read_csv(INPUT_FILE)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"], utc=True
    )

    # Sort and remove duplicate timestamps.
    df = (
        df.sort_values("timestamp")
        .drop_duplicates(subset="timestamp", keep="last")
        .set_index("timestamp")
    )

    cleaned_segments = []

    # Split the dataset wherever a gap exceeds 30 seconds.
    gaps = df.index.to_series().diff()
    segment_ids = (gaps > pd.Timedelta(
        seconds=MAX_GAP_SECONDS
    )).cumsum()

    for segment_id, segment in df.groupby(segment_ids):
        if segment.empty:
            continue

        # Resample each continuous segment separately.
        resampled = segment.resample(
            RESAMPLE_INTERVAL
        ).mean()

        # Fill only short gaps inside each segment.
        resampled = resampled.interpolate(
            method="time",
            limit=2,
            limit_area="inside"
        )

        cleaned_segments.append(resampled)

    cleaned = pd.concat(cleaned_segments)
    cleaned = cleaned.dropna().reset_index()

    cleaned.to_csv(OUTPUT_FILE, index=False)

    print("\nDATA CLEANING COMPLETED")
    print("-----------------------")
    print(f"Original observations: {len(df)}")
    print(f"Cleaned observations: {len(cleaned)}")
    print(f"Output file: {OUTPUT_FILE}")

    print("\nCleaned data overview:")
    print(cleaned.describe().round(4))

    print("\nSampling intervals:")
    intervals = cleaned["timestamp"].diff().dt.total_seconds()
    print(intervals.describe())


if __name__ == "__main__":
    main()
