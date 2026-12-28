import asyncio

from prometheus_client import Counter, start_http_server
from redis.asyncio import Redis

from aiokafka import AIOKafkaConsumer, TopicPartition
from pydantic import ValidationError

from . import storage
from .events import BROKER, GROUP, TOPIC, Article


PROCESSED = Counter("news_events", "Результат обработки статьи", ["result"])


async def process(consumer, record, cache):
    try:
        article = Article.model_validate_json(record.value or b"")
    except ValidationError:
        # Невалидное сообщение не должно навсегда остановить раздел.
        outcome = "invalid"
    else:
        saved = await asyncio.to_thread(
            storage.save, article, record.partition, record.offset
        )
        outcome = "saved" if saved else "duplicate"

        # Повтор после сбоя между SQLite и Redis тоже обновляет версию.
        await cache.incr("cache:version")

    # При ошибке SQLite сюда не попадём. После перезапуска запись придёт снова.
    partition = TopicPartition(record.topic, record.partition)
    await consumer.commit({partition: record.offset + 1})
    PROCESSED.labels(outcome).inc()
    print(f"{outcome} partition={record.partition} offset={record.offset}")


async def main():
    storage.init()
    start_http_server(9101)
    cache = Redis(host="redis")
    consumer = AIOKafkaConsumer(
        TOPIC, bootstrap_servers=BROKER, group_id=GROUP,
        enable_auto_commit=False, auto_offset_reset="earliest",
    )
    await consumer.start()
    try:
        async for record in consumer:
            await process(consumer, record, cache)
    finally:
        await consumer.stop()
        await cache.aclose()


if __name__ == "__main__":
    asyncio.run(main())
