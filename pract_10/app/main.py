import json

import redis
from fastapi import FastAPI, HTTPException, Response
from pika.exceptions import AMQPError

from . import feeds, jobs, metrics, storage

app = FastAPI(title="Новости кампуса · Практика 10")
storage.init()
app.middleware("http")(metrics.observe)
app.get("/metrics")(metrics.expose)
cache = redis.Redis(host="redis", decode_responses=True)


@app.get("/feeds")
def catalog():
    return feeds.SOURCES


@app.get("/health")
def health():
    return storage.query("SELECT COUNT(*) AS articles FROM articles")[0]


@app.post("/feeds/refresh", status_code=202)
def refresh(feed: str = "postgres"):
    if feed not in feeds.SOURCES:
        raise HTTPException(404, "Неизвестный источник")
    try:
        return jobs.enqueue(feed)
    except AMQPError as error:
        raise HTTPException(503, "Нет подтверждения RabbitMQ") from error


@app.get("/jobs/{job_id}")
def job_result(job_id: str):
    rows = storage.query("SELECT * FROM jobs WHERE id = ?", (job_id,))
    if not rows:
        raise HTTPException(404, "Результат ещё не готов или id неизвестен")
    return rows[0]


@app.get("/articles")
def articles(response: Response, source: str | None = None):
    version = cache.get("cache:version") or "0"
    key = f"articles:v{version}:{json.dumps(source)}"
    raw = cache.get(key)
    result = "HIT" if raw is not None else "MISS"
    response.headers["X-Cache"] = result
    metrics.CACHE.labels(result).inc()
    if raw is not None:
        return json.loads(raw)
    items = storage.query("""
        SELECT * FROM articles WHERE (? IS NULL OR source = ?) ORDER BY id DESC
    """, (source, source))
    page = {"count": len(items), "items": items}
    cache.setex(key, 60, json.dumps(page))
    return page
