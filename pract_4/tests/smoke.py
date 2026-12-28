"""Сквозная проверка с реальной лентой. Запускать при работающем стенде."""
import os
import time
from urllib.parse import urlencode, urlsplit

import requests as http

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
assert receipt["feeds"][0]["entries_received"] > 0 and not receipt["feeds"][0]["errors"]
path = "/articles?" + urlencode({"source": FEED})
page = request(path).json()
rows = page["items"]
assert len({r["link"] for r in rows}) == page["count"] > 0
assert all(r["source"] == FEED and urlsplit(r["link"]).hostname for r in rows)
assert request(path).headers["X-Cache"] == "HIT"
print("OK", FEED, page["count"], rows[0]["link"])
