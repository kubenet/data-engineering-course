import json
from pathlib import Path

import feedparser
import httpx
from pydantic import ValidationError

from .events import Article

SOURCES = json.loads(Path(__file__).with_name("feeds.json").read_text(encoding="utf-8"))


def read_feed(source: str) -> list[Article]:
    """Адрес выбирается только из каталога. Один запрос читает до 20 записей."""
    try:
        response = httpx.get(SOURCES[source]["url"], follow_redirects=True, timeout=12)
        response.raise_for_status()
    except httpx.HTTPError as error:
        raise ValueError(f"{source}: не удалось получить RSS ({error})") from error

    articles = []
    for entry in feedparser.parse(response.content).entries[:20]:
        try:
            article = Article(source=source, title=entry.get("title"),
                              link=entry.get("link"), html=entry.get("summary", ""))
        except ValidationError:
            continue
        articles.append(article)
    if not articles:
        raise ValueError(f"{source}: нет записей с корректным заголовком и ссылкой")
    return articles
