import asyncio

from aiokafka import AIOKafkaConsumer, TopicPartition
from pydantic import ValidationError

from . import storage
from .events import BROKER, GROUP, TOPIC, Article


async def process(consumer, record):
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
        # TODO 5: выведите источник и ссылку для корректного события.

    # При ошибке SQLite сюда не попадём. После перезапуска запись придёт снова.
    partition = TopicPartition(record.topic, record.partition)
    await consumer.commit({partition: record.offset + 1})
    print(f"{outcome} partition={record.partition} offset={record.offset}")


async def main():
    storage.init()
    consumer = AIOKafkaConsumer(
        TOPIC, bootstrap_servers=BROKER, group_id=GROUP,
        enable_auto_commit=False, auto_offset_reset="earliest",
    )
    await consumer.start()
    try:
        async for record in consumer:
            await process(consumer, record)
    finally:
        await consumer.stop()


if __name__ == "__main__":
    asyncio.run(main())
