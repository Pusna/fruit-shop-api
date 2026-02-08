import json
import aio_pika
from typing import List
from schemas import OrderItem
from settings import settings
import logging

connection: aio_pika.RobustConnection | None = None
channel: aio_pika.Channel | None = None
exchange: aio_pika.Exchange | None = None

logger = logging.getLogger('RabbitProducer')


async def init_rabbit():
    global connection, channel, exchange

    connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
    channel = await connection.channel()

    exchange = await channel.declare_exchange(
        "fruit_events",
        aio_pika.ExchangeType.FANOUT,
    )

    logger.info("RabbitMQ Producer is connected to Exchange 'fruit_events'")


async def close_rabbit():
    if connection:
        await connection.close()


async def send_to_rabbitmq(message: dict):
    if not exchange:
        await init_rabbit()

    await exchange.publish(
        aio_pika.Message(body=json.dumps(message).encode('utf-8')),
        routing_key=""
    )

    logger.info("Сообщение отправленно в эфир!")
