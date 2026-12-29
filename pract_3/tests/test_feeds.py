import unittest
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from app import feeds, poll
from app.main import app


class FeedTest(unittest.IsolatedAsyncioTestCase):
    async def test_transient_timeout(self):
        response = httpx.Response(200, content=b"xml", request=httpx.Request("GET", "https://www.postgresql.org/news.rss"))
        with patch.object(httpx.AsyncClient, "get", side_effect=[httpx.ReadTimeout("timeout"), response]):
            self.assertEqual(await feeds.load("postgres"), b"xml")

    async def test_external_feed(self):
        data = b"<rss><channel><item><title>Pgpool-II 4.8.0 released.</title>" \
               b"<link>https://www.postgresql.org/about/news/pgpool-ii-480-released-3503/</link></item></channel></rss>"
        response = httpx.Response(200, content=data, request=httpx.Request("GET", "https://www.postgresql.org/news.rss"))
        with patch.object(httpx.AsyncClient, "get", return_value=response) as get:
            content = await feeds.load("postgres")
            get.assert_awaited_once_with(feeds.CATALOG["postgres"]["url"])
        articles, _ = feeds.parse("postgres", content)
        self.assertEqual(articles[0].source, "postgres")

    def test_catalog(self):
        self.enterContext(patch("app.main.storage.init"))
        with patch("app.main.AIOKafkaProducer", return_value=AsyncMock()), TestClient(app) as client:
            sources = client.get("/feeds").json()
            self.assertGreaterEqual(len(sources), 20)
            self.assertIn("postgres", sources)
            self.assertEqual(len({entry["url"] for entry in sources.values()}), len(sources))
            response = client.post("/feeds/refresh", params={"feed": "https://www.postgresql.org/news.rss"})
            self.assertEqual(response.status_code, 422)

    def test_poll_continues_after_error(self):
        def handler(request):
            if request.url.params["feed"] == "broken":
                return httpx.Response(502)
            return httpx.Response(202, json={"published": 1, "skipped": 0})

        with patch.object(poll, "CATALOG", {"broken": {}, "ok": {}}):
            with httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler)) as client:
                self.assertEqual(poll.run_once(client), ["broken"])
