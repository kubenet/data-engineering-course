import sqlite3
from contextlib import closing
from pathlib import Path

from bs4 import BeautifulSoup

from .events import Article

DB = Path("data/news.db")


def connect():
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def init():
    DB.parent.mkdir(exist_ok=True)
    with closing(connect()) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, feed TEXT, status TEXT, received INTEGER, error TEXT
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY,
                source TEXT NOT NULL,
                title TEXT NOT NULL,
                link TEXT UNIQUE NOT NULL,
                body_text TEXT NOT NULL,
                word_count INTEGER NOT NULL
            )
        """)


def save(article: Article) -> bool:
    soup = BeautifulSoup(article.html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    words = soup.get_text(" ", strip=True).split()
    # Выход из with db фиксирует транзакцию до возврата из функции.
    with closing(connect()) as db, db:
        result = db.execute("""
            INSERT INTO articles
                (source, title, link, body_text, word_count)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(link) DO NOTHING
        """, (article.source, article.title, str(article.link),
              " ".join(words), len(words)))
        return result.rowcount == 1


def query(sql, params=()):
    with closing(connect()) as db:
        return [dict(row) for row in db.execute(sql, params)]


def finish(job, received, error=None):
    with closing(connect()) as db, db:
        db.execute("INSERT OR REPLACE INTO jobs VALUES (?, ?, ?, ?, ?)",
                   (job["id"], job["feed"], "failed" if error else "done", received, error))
