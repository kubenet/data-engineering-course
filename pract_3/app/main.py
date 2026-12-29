import asyncio
from contextlib import asynccontextmanager

import httpx
from aiokafka import AIOKafkaProducer
from aiokafka.errors import KafkaError
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import RedirectResponse

from . import feeds, storage
from .events import BROKER, TOPIC, Article


@asynccontextmanager
async def lifespan(app: FastAPI):
    storage.init()
    producer = AIOKafkaProducer(bootstrap_servers=BROKER, enable_idempotence=True)
    await producer.start()
    app.state.producer = producer
    try:
        yield
    finally:
        await producer.stop()


app = FastAPI(title="Практика 5 · Новости в Kafka", lifespan=lifespan)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/health", summary="Проверить чтение SQLite")
def health():
    return storage.query("SELECT COUNT(*) AS articles FROM articles")[0]


@app.post("/events", status_code=202, summary="Отправить статью в Kafka")
async def publish(article: Article, request: Request):
    try:
        result = await asyncio.wait_for(
            request.app.state.producer.send_and_wait(
                TOPIC, key=str(article.link).encode(),
                value=article.model_dump_json().encode(),
            ), timeout=10,
        )
    except (KafkaError, TimeoutError) as error:
        raise HTTPException(503, "Нет подтверждения Kafka") from error
    return {"link": str(article.link), "partition": result.partition, "offset": result.offset}


@app.get("/feeds", summary="Список интернет-источников")
def catalog():
    return feeds.CATALOG


@app.post("/feeds/refresh", status_code=202, summary="Отправить до 20 статей из RSS")
async def refresh(request: Request, feed: feeds.Feed = feeds.Feed.postgres):
    try:
        data = await feeds.load(feed.value)
    except httpx.HTTPError as error:
        raise HTTPException(502, "Не удалось загрузить RSS") from error
    articles, skipped = await asyncio.to_thread(feeds.parse, feed.value, data)
    if not articles:
        raise HTTPException(502, "В RSS нет подходящих статей")
    records = [await publish(article, request) for article in articles]
    return {"published": len(records), "skipped": skipped, "records": records}


@app.get("/articles", summary="Прочитать обработанные статьи")
def articles(limit: int = Query(20, ge=1, le=100),
             offset: int = Query(0, ge=0, le=2**63 - 1), source: str | None = None):
    items = storage.query("""
        SELECT * FROM articles WHERE (? IS NULL OR source = ?)
        ORDER BY id DESC LIMIT ? OFFSET ?
    """, (source, source, limit, offset))
    return {"count": len(items), "items": items}


@app.get("/articles/{article_id}", summary="Найти статью по номеру SQLite")
def article(article_id: int):
    rows = storage.query("SELECT * FROM articles WHERE id = ?", (str(article_id),))
    if not rows:
        raise HTTPException(404, "Статья не найдена")
    return rows[0]


@app.get("/stats", summary="Сколько статей и слов получено по каждому источнику")
def stats():
    return storage.query("""
        SELECT source, COUNT(*) AS articles, SUM(word_count) AS words
        FROM articles GROUP BY source ORDER BY source
    """)
