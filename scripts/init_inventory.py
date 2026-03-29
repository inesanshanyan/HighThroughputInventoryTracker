"""
Initialise the flash-sale inventory in Redis.

Usage:
    python -m scripts.init_inventory          # defaults to 500
    python -m scripts.init_inventory --count 1000
"""

import argparse

import requests

from app.config import APP_HOST, APP_PORT, DEFAULT_STOCK


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize flash-sale inventory")
    parser.add_argument(
        "--count",
        type=int,
        default=DEFAULT_STOCK,
        help=f"Number of items to stock (default: {DEFAULT_STOCK})",
    )
    parser.add_argument(
        "--host",
        default=APP_HOST if APP_HOST != "0.0.0.0" else "localhost",
        help="API host",
    )
    parser.add_argument("--port", type=int, default=APP_PORT, help="API port")
    args = parser.parse_args()

    url = f"http://{args.host}:{args.port}/init"
    resp = requests.post(url, params={"count": args.count}, timeout=5)
    resp.raise_for_status()
    data = resp.json()
    print(f"Inventory initialized: {data}")


if __name__ == "__main__":
    main()
