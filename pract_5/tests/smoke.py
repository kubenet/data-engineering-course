"""Сквозная проверка запущенного стенда. Создаёт одну уникальную статью."""
import time
from uuid import uuid4

import httpx

source = f"check-{uuid4().hex}"
event = {
    "source": source, "title": "Проверка", "link": f"https://example.org/{source}",
    "html": "<p>Раз два <b>три</b></p>",
}
with httpx.Client(base_url="http://127.0.0.1:8000", timeout=15) as client:
    receipts = []
    for _ in range(2):
        response = client.post("/events", json=event)
        response.raise_for_status()
        assert response.status_code == 202
        receipts.append(response.json())
    first, second = receipts
    assert first["partition"] == second["partition"]
    assert first["offset"] < second["offset"]
    for _ in range(60):
        items = client.get("/articles", params={"source": source}).raise_for_status().json()["items"]
        if items:
            break
        time.sleep(0.5)
    assert len(items) == 1, "Проверьте журнал worker"
    row = items[0]
    assert row["word_count"] == 3 and row["body_text"] == "Раз два три"
    assert row["kafka_partition"] == first["partition"] and row["kafka_offset"] == first["offset"]
    assert client.get(f"/articles/{row['id']}").json() == row
    print("OK", source, receipts)
