"""Опрос каталога из контейнера API, однократно или по расписанию."""
import argparse
import time

import httpx

from .feeds import CATALOG


def run_once(client):
    failed = []
    for name in CATALOG:
        try:
            response = client.post("/feeds/refresh", params={"feed": name})
            result = response.raise_for_status().json()
        except httpx.HTTPError as error:
            failed.append(name)
            print(f"{name}: {error}")
            continue
        print(f"{name}: published={result['published']} skipped={result['skipped']}")
    print(f"Всего {len(CATALOG)}, ошибок {len(failed)}", failed)
    return failed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", type=int, help="Пауза между циклами в секундах")
    args = parser.parse_args()
    if args.interval is not None and args.interval <= 0:
        parser.error("Укажите положительный интервал")
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=240) as client:
        while True:
            errors = run_once(client)
            if args.interval is None:
                raise SystemExit(int(bool(errors)))
            time.sleep(args.interval)
