import json
import os
import random
import statistics
import time

from app import cache, config, database
from app.redis_client import redis_client, redis_is_fake

# Количество измеряемых операций.
BENCH_OPS = int(os.getenv("BENCH_OPS", "300"))


def ensure_articles() -> list[int]:
    with database.get_db() as conn:
        rows = conn.execute("SELECT id FROM articles WHERE source IN (SELECT value FROM json_each(?))",
                            (json.dumps(list(config.FEEDS)),)).fetchall()
    if not rows:
        raise SystemExit("Сначала загрузите RSS через POST /feeds/refresh")
    return [row[0] for row in rows]


def warm_cache(article_ids: list[int]) -> None:
    """
    Предварительно заполняет кэш статьями.
    """

    for article_id in article_ids:
        cache.get_article_cached(article_id)


def bench_sqlite(article_ids: list[int], operations: int) -> list[float]:
    """
    Измеряет время чтения статьи из SQLite.
    """

    times = []

    for _ in range(operations):
        article_id = random.choice(article_ids)

        start = time.perf_counter()

        with database.get_db() as conn:
            database.get_article_by_id(conn, article_id)

        times.append(time.perf_counter() - start)

    return times


def bench_redis(article_ids: list[int], operations: int) -> list[float]:
    """
    Измеряет время чтения статьи из Redis.
    """

    times = []

    for _ in range(operations):
        article_id = random.choice(article_ids)
        key = f"article:{article_id}"

        start = time.perf_counter()

        raw = redis_client.get(key)

        if raw is None:
            # Если ключ неожиданно истёк, восстанавливаем кэш.
            cache.get_article_cached(article_id)
        else:
            # Имитируем реальное использование: данные нужно десериализовать.
            json.loads(raw)

        times.append(time.perf_counter() - start)

    return times


def percentile(values: list[float], percent: int) -> float:
    """
    Возвращает процентиль для списка значений.
    """

    if not values:
        return 0.0

    sorted_values = sorted(values)
    index = int(len(sorted_values) * percent / 100)

    if index >= len(sorted_values):
        index = len(sorted_values) - 1

    return sorted_values[index]


def summarize(name: str, times: list[float]) -> float:
    """
    Печатает статистику и возвращает медиану в миллисекундах.
    """

    mean_ms = statistics.mean(times) * 1000
    median_ms = statistics.median(times) * 1000
    p95_ms = percentile(times, 95) * 1000

    print(f"{name:10} | {mean_ms:12.4f} | {median_ms:13.4f} | {p95_ms:10.4f}")

    return median_ms


def main() -> None:
    """
    Запуск бенчмарка.
    """

    database.init_db()

    article_ids = ensure_articles()

    if not article_ids:
        print("Статьи не найдены и не созданы.")
        return

    random.seed(42)

    print()
    print("Бенчмарк чтения статей")
    print("----------------------")
    print(f"Статей в базе: {len(article_ids)}")
    print(f"Операций: {BENCH_OPS}")
    print(f"Redis fake: {redis_is_fake}")
    print()

    if redis_is_fake:
        print("Внимание: используется фейковый Redis.")
        print("Результаты не отражают реальную скорость сервера Redis.")
        print()

    # Сначала прогреваем кэш, чтобы сравнивать чтение из кэша и чтение из БД.
    warm_cache(article_ids)

    sqlite_times = bench_sqlite(article_ids, BENCH_OPS)
    redis_times = bench_redis(article_ids, BENCH_OPS)

    print("Хранилище  | Среднее, мс | Медиана, мс | P95, мс")
    print("-----------+-------------+---------------+-----------")

    sqlite_median = summarize("SQLite", sqlite_times)
    redis_median = summarize("Redis", redis_times)

    print()

    if redis_median > 0:
        speedup = sqlite_median / redis_median
        print(f"Отношение скорости медианы SQLite/Redis: {speedup:.2f}x")

    if redis_is_fake:
        print()
        print("Для корректного сравнения запустите реальный Redis.")
        print("Например, через Docker:")
        print("    docker run -d -p 6379:6379 redis:7-alpine")


if __name__ == "__main__":
    main()