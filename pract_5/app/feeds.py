import asyncio
import json
from enum import Enum
from pathlib import Path

import feedparser
import httpx
from pydantic import ValidationError

from .events import Article

CATALOG = json.loads(Path(__file__).with_name("feeds.json").read_text(encoding="utf-8"))
Feed = Enum("Feed", {name: name for name in ["demo", *CATALOG]}, type=str)


async def load(feed: str) -> bytes:
    if feed == "demo":
        return Path(__file__).with_name("demo.xml").read_bytes()
    async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
        url = CATALOG[feed]["url"]
        try:
            response = await client.get(url)
        except httpx.TransportError:
            # Повторяем только чтение XML, пока ещё ничего не отправлено в Kafka.
            await asyncio.sleep(1)
            response = await client.get(url)
        return response.raise_for_status().content


def parse(feed: str, data: bytes):
    entries = feedparser.parse(data).entries[:20]
    articles = []
    for entry in entries:
        try:
            articles.append(Article(
                source=feed, title=entry.get("title"), link=entry.get("link"),
                html=entry.get("summary", ""),
            ))
        except ValidationError:
            continue
    return articles, len(entries) - len(articles)
