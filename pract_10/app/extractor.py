import asyncio

from aiokafka import AIOKafkaProducer

from . import jobs
from .events import BROKER, TOPIC
from .feeds import read_feed


async def publish(feed):
    articles = read_feed(feed)
    producer = AIOKafkaProducer(bootstrap_servers=BROKER, enable_idempotence=True)
    async with producer:
        for article in articles:
            record = await producer.send_and_wait(
                TOPIC, key=str(article.link).encode(), value=article.model_dump_json().encode()
            )
            print(f"published partition={record.partition} offset={record.offset} link={article.link}")
    return len(articles)


def process(feed):
    return asyncio.run(publish(feed))


if __name__ == "__main__":
    jobs.consume(process)
