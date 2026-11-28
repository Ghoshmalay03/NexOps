
import sys
import time
import requests
from concurrent.futures import ThreadPoolExecutor

API_URL = "http://localhost:8080/health"


def send_request():
    try:
        response = requests.get(API_URL, timeout=5)
        return response.status_code == 200
    except requests.RequestException:
        return False


def run_worker(end_time, interval):
    successful = 0
    failed = 0
    next_request = time.monotonic()

    while time.monotonic() < end_time:
        result = send_request()

        if result:
            successful += 1
        else:
            failed += 1

        next_request += interval
        delay = next_request - time.monotonic()

        if delay > 0:
            time.sleep(delay)

    return successful, failed


def run_load(duration, workers, target_rps):
    end_time = time.monotonic() + duration

    # Divide the target request rate across workers.
    interval = workers / target_rps

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [
            executor.submit(run_worker, end_time, interval)
            for _ in range(workers)
        ]

        results = [future.result() for future in futures]

    successful = sum(result[0] for result in results)
    failed = sum(result[1] for result in results)

    print(f"\nDuration: {duration} seconds")
    print(f"Workers: {workers}")
    print(f"Target RPS: {target_rps}")
    print(f"Successful requests: {successful}")
    print(f"Failed requests: {failed}")
    print(f"Actual throughput: {successful / duration:.2f} requests/sec")


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    duration = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    target_rps = float(sys.argv[3]) if len(sys.argv) > 3 else 5

    if workers < 1 or duration < 1 or target_rps <= 0:
        raise ValueError("Workers, duration and target RPS must be positive.")

    print("Starting controlled load test")
    print(f"Workers: {workers}")
    print(f"Duration: {duration} seconds")
    print(f"Target: {target_rps} requests/sec")

    run_load(duration, workers, target_rps)
