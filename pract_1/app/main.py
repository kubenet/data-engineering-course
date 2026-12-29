from fastapi import FastAPI, HTTPException
from pika.exceptions import AMQPError

from . import feeds, jobs, storage

app = FastAPI(title="Новости кампуса · Практика 2")
storage.init()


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
def articles(source: str | None = None):
    items = storage.query("""
        SELECT * FROM articles WHERE (? IS NULL OR source = ?) ORDER BY id DESC
    """, (source, source))
    page = {"count": len(items), "items": items}
    return page
