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


catalog = request("/feeds").json()
print(FEED, catalog[FEED]["url"])
receipt = request("/feeds/refresh?" + urlencode({"feed": FEED}), "POST").json()
assert receipt["published"] == len(receipt["records"]) > 0
expected = {row["link"] for row in receipt["records"]}
path = "/articles?" + urlencode({"source": FEED, "limit": 100})
for _ in range(60):
    page = request(path).json()
    if expected <= {row["link"] for row in page["items"]}:
        break
    time.sleep(0.5)
else:
    raise AssertionError("Проверьте журнал worker и страницы архива")
rows = page["items"]
assert len({r["link"] for r in rows}) == page["count"] > 0
assert all(r["source"] == FEED and urlsplit(r["link"]).hostname for r in rows)
assert all(len(r["body_text"].split()) == r["word_count"] for r in rows)
print("OK", FEED, page["count"], rows[0]["link"])
