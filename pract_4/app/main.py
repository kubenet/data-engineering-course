from fastapi import FastAPI, HTTPException

from . import feeds, metrics, storage

app = FastAPI(title="Новости кампуса · Практика 6")
storage.init()
app.middleware("http")(metrics.observe)
app.get("/metrics")(metrics.expose)


@app.get("/feeds")
def catalog():
    return feeds.SOURCES


@app.get("/health")
def health():
    return storage.query("SELECT COUNT(*) AS articles FROM articles")[0]


@app.post("/feeds/refresh")
def refresh(feed: str = "postgres"):
    if feed not in feeds.SOURCES:
        raise HTTPException(404, "Неизвестный источник")
    try:
        articles = feeds.read_feed(feed)
    except ValueError as error:
        raise HTTPException(502, str(error)) from error
    saved = 0
    for article in articles:
        inserted = storage.save(article)
        # TODO 6: увеличьте счётчик для saved или duplicate.
        saved += inserted
    return {"feed": feed, "received": len(articles), "saved": saved, "duplicate": len(articles) - saved}


@app.get("/articles/{article_id}")
def article(article_id: int):
    rows = storage.query("SELECT * FROM articles WHERE id = ?", (str(article_id),))
    if not rows:
        raise HTTPException(404, "Статья не найдена")
    return rows[0]


@app.get("/articles")
def articles(source: str | None = None):
    items = storage.query("""
        SELECT * FROM articles WHERE (? IS NULL OR source = ?) ORDER BY id DESC
    """, (source, source))
    page = {"count": len(items), "items": items}
    return page
