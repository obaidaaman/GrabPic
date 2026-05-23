import aio_pika
import json
import os
import ssl
import certifi
from dotenv import load_dotenv

load_dotenv()

async def create_rabbitmq_connection(ssl_context: ssl.SSLContext = None):
    if ssl_context is None:
        ssl_context = ssl.create_default_context(cafile=certifi.where())
    connection = await aio_pika.connect_robust(os.getenv("RABBIT_URI"))
    return connection

async def declare_queues(channel):
    await channel.declare_queue(
        "image_queue",
        durable=True,
        arguments={
            "x-queue-type": "quorum",
            "x-dead-letter-exchange": "",
            "x-dead-letter-routing-key": "image_queue_failed"
        }
    )
    await channel.declare_queue(
        "image_queue_retry",
        durable=True,
        arguments={
            "x-queue-type": "quorum",
            "x-message-ttl": 10000,              
            "x-dead-letter-exchange": "",
            "x-dead-letter-routing-key": "image_queue"
        }
    )
    await channel.declare_queue("image_queue_failed", durable=True)