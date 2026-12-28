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
        db.execute("BEGIN IMMEDIATE")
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
                word_count INTEGER NOT NULL,
                kafka_partition INTEGER NOT NULL,
                kafka_offset INTEGER NOT NULL
            )
        """)

        # Базы от предыдущего запуска сохраняют уже загруженные статьи.
        columns = {row["name"] for row in db.execute("PRAGMA table_info(articles)")}
        if "domain" not in columns:
            db.execute("ALTER TABLE articles ADD COLUMN domain TEXT")
        db.commit()


def extract_domain(link: str) -> str:
    # TODO 10: верните имя хоста в нижнем регистре.
    return ""


def save(article: Article, partition: int, offset: int) -> bool:
    soup = BeautifulSoup(article.html, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    words = soup.get_text(" ", strip=True).split()
    # Выход из with db фиксирует транзакцию до возврата в worker.
    with closing(connect()) as db, db:
        result = db.execute("""
            INSERT INTO articles
                (source, title, link, body_text, word_count, kafka_partition, kafka_offset, domain)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(link) DO NOTHING
        """, (article.source, article.title, str(article.link),
              " ".join(words), len(words), partition, offset, extract_domain(str(article.link))))
        return result.rowcount == 1


def query(sql, params=()):
    with closing(connect()) as db:
        return [dict(row) for row in db.execute(sql, params)]


def finish(job, received, error=None):
    with closing(connect()) as db, db:
        db.execute("INSERT OR REPLACE INTO jobs VALUES (?, ?, ?, ?, ?)",
                   (job["id"], job["feed"], "failed" if error else "done", received, error))
