"""
Flash Sale Load Test — Concurrent User Simulation.

Simulates TOTAL_USERS users simultaneously attempting to buy from a
stock of TOTAL_STOCK items.  Expected result: exactly TOTAL_STOCK
successes, the rest rejected, final stock = 0.

Usage:
    python -m scripts.load_test
    python -m scripts.load_test --users 2000 --stock 500 --workers 200
"""

import argparse
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

from app.config import APP_HOST, APP_PORT, DEFAULT_STOCK


def attempt_purchase(base_url: str, user_id: str) -> bool:
    """POST /buy and return True on success (HTTP 200)."""
    try:
        resp = requests.post(
            f"{base_url}/buy",
            json={"user_id": user_id},
            timeout=10,
        )
        return resp.status_code == 200
    except requests.RequestException:
        return False


def run_load_test(
    base_url: str,
    total_stock: int,
    total_users: int,
    max_workers: int,
) -> None:
    print("\n--- Flash Sale Load Test ---\n")

    # 1. Initialise inventory
    resp = requests.post(f"{base_url}/init", params={"count": total_stock}, timeout=5)
    resp.raise_for_status()
    print(f"Inventory initialized to {total_stock} items.")

    # 2. Fire concurrent purchases
    successes = 0
    failures = 0
    lock = threading.Lock()
    start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(attempt_purchase, base_url, f"user_{i}"): i
            for i in range(total_users)
        }
        for future in as_completed(futures):
            if future.result():
                with lock:
                    successes += 1
            else:
                with lock:
                    failures += 1

    elapsed = time.perf_counter() - start

    # 3. Check final stock
    remaining = requests.get(f"{base_url}/stock", timeout=5).json()["remaining"]

    # 4. Report
    print(f"\nTotal purchase attempts: {total_users}")
    print(f"Successful purchases:   {successes}")
    print(f"Out-of-stock responses: {failures}")
    print(f"Final stock in Redis:   {remaining}")
    print(f"Time elapsed:           {elapsed:.2f}s")
    print(f"Throughput:             {total_users / elapsed:.0f} req/s")

    # 5. Validate
    print()
    if successes == total_stock and remaining == 0:
        print("PASS: No overselling detected!")
    elif successes > total_stock:
        print(f"FAIL: Oversold! {successes} purchases for {total_stock} items.")
    elif remaining < 0:
        print(f"FAIL: Negative stock ({remaining}).")
    else:
        print(
            f"WARN: {successes} successes (expected {total_stock}), "
            f"remaining={remaining}. Possible network errors."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Flash-sale load test")
    parser.add_argument("--stock", type=int, default=DEFAULT_STOCK, help="Items to initialise")
    parser.add_argument("--users", type=int, default=1000, help="Concurrent user requests")
    parser.add_argument("--workers", type=int, default=100, help="Thread-pool size")
    host = APP_HOST if APP_HOST != "0.0.0.0" else "localhost"
    parser.add_argument("--host", default=host, help="API host")
    parser.add_argument("--port", type=int, default=APP_PORT, help="API port")
    args = parser.parse_args()

    base_url = f"http://{args.host}:{args.port}"
    run_load_test(base_url, args.stock, args.users, args.workers)


if __name__ == "__main__":
    main()
