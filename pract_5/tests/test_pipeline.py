import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from aiokafka import TopicPartition
from fastapi.testclient import TestClient

from app import feeds, storage, worker
from app.events import Article, TOPIC
from app.main import app


class PipelineTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.enterContext(patch.object(storage, "DB", Path(directory.name) / "test.db"))
        storage.init()
        self.consumer = AsyncMock()
        self.article = Article(
            source="postgres", title="Pgpool-II 4.8.0 released.",
            link="https://www.postgresql.org/about/news/pgpool-ii-480-released-3503/",
            html="<p>Pgpool-II <b>4.8.0</b> released.</p>",
        )
        self.record = SimpleNamespace(topic=TOPIC, partition=2, offset=7,
                                      value=self.article.model_dump_json().encode())

    async def test_redelivery(self):
        await worker.process(self.consumer, self.record)
        self.consumer.commit.assert_awaited_once_with({TopicPartition(TOPIC, 2): 8})
        await worker.process(self.consumer, self.record)
        rows = storage.query("SELECT * FROM articles")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["body_text"], "Pgpool-II 4.8.0 released.")
        self.assertEqual(rows[0]["word_count"], 3)

    async def test_failure_does_not_commit(self):
        with patch.object(storage, "save", side_effect=sqlite3.OperationalError):
            with self.assertRaises(sqlite3.OperationalError):
                await worker.process(self.consumer, self.record)
        self.consumer.commit.assert_not_awaited()

    async def test_invalid_record(self):
        self.record.value = b"{}"
        await worker.process(self.consumer, self.record)
        self.consumer.commit.assert_awaited_once()
        self.assertEqual(storage.query("SELECT * FROM articles"), [])

    def test_api_only_publishes(self):
        with patch("app.main.AIOKafkaProducer", return_value=AsyncMock()) as producer:
            producer.return_value.send_and_wait.return_value = SimpleNamespace(partition=0, offset=5)
            with TestClient(app) as client:
                self.assertEqual(client.post("/events", json={}).status_code, 422)
                with patch.object(feeds, "load", return_value=b""), patch.object(
                    feeds, "parse", return_value=([self.article], 0)
                ):
                    response = client.post("/feeds/refresh")
                self.assertEqual(response.status_code, 202)
                self.assertEqual(response.json()["published"], 1)
                self.assertEqual(producer.return_value.send_and_wait.await_count, 1)
                self.assertEqual(client.get("/stats").json(), [])
