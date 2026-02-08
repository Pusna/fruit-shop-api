import json
import asyncio
import aio_pika
from sqlalchemy import update
from models import Product
from database import async_session
import logging


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("InventoryService")

RABBITMQ_URL = "amqp://guest:guest@fruit_rabbitmq:5672/"

async def process_message(message: aio_pika.IncomingMessage):
    async with message.process():
        body = json.loads(message.body.decode('utf-8'))
        logger.info(f" [V] Получено сообщение: {body}")

        items = body.get("items", [])
        email = body.get("email")

        logger.info(f" [V] Заказ от {email}, обновляю склад ...")

        try:
            async with async_session() as db:
                for item in items:
                    p_id = item['product_id']
                    qty_sold = item['quantity']

                    stmt = (
                        update(Product)
                        .where(Product.id == p_id)
                        .where(Product.quantity >= qty_sold)
                        .values(quantity=Product.quantity - qty_sold)
                    )

                    result = await db.execute(stmt)

                    if result.rowcount <= 0:
                        logger.error(f"ОШИБКА: Недостаточно товара ID {p_id} (или нет такого ID). Попытка купить {qty_sold} шт.")
                    else:
                        logger.info(f"УСПЕХ: Списано {qty_sold} шт. товара ID {p_id}")

                await db.commit()

        except Exception as e:
            logger.error(f"Ошибка логики: {e}")

async def start_consuming():
    while True:
        try:
            logger.info("Подключение к RabbitMQ...")
            connection = await aio_pika.connect_robust(RABBITMQ_URL)
            channel = await connection.channel()

            await channel.set_qos(prefetch_count=1)

            exchange = await channel.declare_exchange("fruit_events", aio_pika.ExchangeType.FANOUT)

            queue = await channel.declare_queue("inventory_queue", durable=True)


            await queue.bind(exchange)
            logger.info("[*] Склад слушает эфир 'fruit_events'...")

            await queue.consume(process_message)

            await asyncio.Future()

        except Exception as e:
            logger.warning(f"RabbitMQ недоступен ({e}). Повтор через 5 сек...")
            await asyncio.sleep(5)