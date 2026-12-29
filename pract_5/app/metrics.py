from time import perf_counter

from fastapi import Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS = Counter("news_http_requests", "Ответы API", ["route", "status"])
DURATION = Histogram("news_http_seconds", "Время обработки запроса", ["route"])
CACHE = Counter("news_cache", "Чтение списка", ["result"])


async def observe(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)
    start = perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        route = getattr(request.scope.get("route"), "path", "unknown")
        REQUESTS.labels(route, str(status)).inc()
        DURATION.labels(route).observe(perf_counter() - start)


def expose():
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})
