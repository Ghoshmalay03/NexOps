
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


def run_load(duration, workers):
    end_time = time.time() + duration
    successful = 0
    failed = 0

    with ThreadPoolExecutor(max_workers=workers) as executor:
        while time.time() < end_time:
            results = list(
                executor.map(lambda _: send_request(), range(workers))
            )
            successful += results.count(True)
            failed += results.count(False)

    print(f"\nDuration: {duration} seconds")
    print(f"Workers: {workers}")
    print(f"Successful requests: {successful}")
    print(f"Failed requests: {failed}")
    print(f"Throughput: {successful / duration:.2f} requests/sec")


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    duration = int(sys.argv[2]) if len(sys.argv) > 2 else 60

    print(f"Starting load test: {workers} workers for {duration} seconds")
    run_load(duration, workers)
