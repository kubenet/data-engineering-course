import json
from contextlib import closing
from uuid import uuid4

import pika

from . import storage

QUEUE = "rss.refresh"


def connect():
    return pika.BlockingConnection(pika.ConnectionParameters(
        host="rabbitmq", credentials=pika.PlainCredentials("student", "student"),
        connection_attempts=3, retry_delay=2, blocked_connection_timeout=10,
    ))


def enqueue(feed):
    job = {"id": uuid4().hex, "feed": feed}
    with closing(connect()) as connection:
        channel = connection.channel()
        channel.queue_declare(queue=QUEUE, durable=True)
        channel.confirm_delivery()
        channel.basic_publish(
            exchange="", routing_key=QUEUE, mandatory=True,
            body=json.dumps(job).encode(), properties=pika.BasicProperties(delivery_mode=2),
        )
    return job


def consume(handle):
    storage.init()

    def receive(channel, delivery, properties, body):
        try:
            job = json.loads(body)
            job_id, feed = job["id"], job["feed"]
        except (ValueError, KeyError, TypeError) as error:
            print(f"invalid: {error}")
            channel.basic_reject(delivery.delivery_tag, requeue=False)
            return
        try:
            count = handle(feed)
        except ValueError as error:
            # Ошибка источника не должна зациклить очередь.
            storage.finish(job, 0, str(error))
            print(f"failed id={job_id} feed={feed} error={error}")
            channel.basic_reject(delivery.delivery_tag, requeue=False)
            return
        storage.finish(job, count)
        # При сбое инфраструктуры соединение закроется без ACK.
        channel.basic_ack(delivery.delivery_tag)
        print(f"ack id={job['id']} feed={job['feed']} count={count}")

    with closing(connect()) as connection:
        channel = connection.channel()
        channel.queue_declare(queue=QUEUE, durable=True)
        channel.basic_qos(prefetch_count=1)
        channel.basic_consume(queue=QUEUE, on_message_callback=receive)
        channel.start_consuming()
