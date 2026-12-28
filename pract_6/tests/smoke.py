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
assert receipt["received"] == receipt["saved"] + receipt["duplicate"] > 0
assert 'news_http_requests_total{route="/feeds/refresh",status="200"}' in request("/metrics").text
path = "/articles?" + urlencode({"source": FEED})
page = request(path).json()
rows = page["items"]
assert len({r["link"] for r in rows}) == page["count"] > 0
assert all(r["source"] == FEED and urlsplit(r["link"]).hostname for r in rows)
assert all(len(r["body_text"].split()) == r["word_count"] for r in rows)
print("OK", FEED, page["count"], rows[0]["link"])
