import unittest
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

from app import feeds, poll
from app.main import app


class FeedTest(unittest.IsolatedAsyncioTestCase):
    async def test_transient_timeout(self):
        response = httpx.Response(200, content=b"xml", request=httpx.Request("GET", "https://example.org"))
        with patch.object(httpx.AsyncClient, "get", side_effect=[httpx.ReadTimeout("timeout"), response]):
            self.assertEqual(await feeds.load("python"), b"xml")

    async def test_external_feed(self):
        data = await feeds.load("demo")
        response = httpx.Response(200, content=data, request=httpx.Request("GET", "https://example.org"))
        with patch.object(httpx.AsyncClient, "get", return_value=response) as get:
            content = await feeds.load("python")
            get.assert_awaited_once_with(feeds.CATALOG["python"]["url"])
        articles, _ = feeds.parse("python", content)
        self.assertEqual(articles[0].source, "python")

    def test_catalog(self):
        self.enterContext(patch("app.main.storage.init"))
        with patch("app.main.AIOKafkaProducer", return_value=AsyncMock()), TestClient(app) as client:
            sources = client.get("/feeds").json()
            self.assertGreaterEqual(len(sources), 20)
            self.assertNotIn("demo", sources)
            self.assertEqual(len({entry["url"] for entry in sources.values()}), len(sources))
            response = client.post("/feeds/refresh", params={"feed": "https://example.org"})
            self.assertEqual(response.status_code, 422)

    def test_poll_continues_after_error(self):
        def handler(request):
            if request.url.params["feed"] == "broken":
                return httpx.Response(502)
            return httpx.Response(202, json={"published": 1, "skipped": 0})

        with patch.object(poll, "CATALOG", {"broken": {}, "ok": {}}):
            with httpx.Client(base_url="http://test", transport=httpx.MockTransport(handler)) as client:
                self.assertEqual(poll.run_once(client), ["broken"])
