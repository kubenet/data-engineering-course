"""Сквозная проверка с реальной лентой. Запускать при работающем стенде."""
import os
import time
from urllib.parse import urlencode, urlsplit

import httpx as http

API = "http://127.0.0.1:8000"
FEED = os.getenv("FEED", "postgres")


def request(path, method="GET"):
    response = http.request(method, API + path, timeout=60)
    if response.status_code >= 400:
        raise RuntimeError(response.text)
    return response


def processed():
    metrics = http.get("http://worker:9101/metrics").text
    return sum(float(line.split()[-1]) for line in metrics.splitlines()
               if line.startswith("news_events_total{"))


before = processed()

catalog = request("/feeds").json()
print(FEED, catalog[FEED]["url"])
receipt = request("/feeds/refresh?" + urlencode({"feed": FEED}), "POST").json()
for _ in range(120):
    result = http.get(API + "/jobs/" + receipt["id"])
    if result.status_code != 404:
        result.raise_for_status()
        receipt = result.json()
        break
    time.sleep(0.5)
assert receipt.get("status") == "done", receipt
assert receipt["received"] > 0
for _ in range(60):
    if processed() - before >= receipt["received"]:
        break
    time.sleep(0.5)
else:
    raise AssertionError("Проверьте журнал worker")
path = "/articles?" + urlencode({"source": FEED})
page = request(path).json()
rows = page["items"]
assert len({r["link"] for r in rows}) == page["count"] > 0
assert all(r["source"] == FEED and urlsplit(r["link"]).hostname for r in rows)
assert all(len(r["body_text"].split()) == r["word_count"] for r in rows)
assert request(path).headers["X-Cache"] == "HIT"
print("OK", FEED, page["count"], rows[0]["link"])
