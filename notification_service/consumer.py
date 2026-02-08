import json
import asyncio
import smtplib

import aio_pika
import logging
import httpx
import aiosmtplib
from email.message import EmailMessage
import os

logger = logging.getLogger("NotificationService")
RABBITMQ_URL = "amqp://guest:guest@fruit_rabbitmq:5672/"

TG_BOT_TOKEN = os.getenv("TG_BOT_TOKEN")
TG_CHAT_ID = os.getenv("TG_CHAT_ID")

SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = os.getenv("SMTP_PORT")
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")


async def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage"

    logger.info(f"📤 Отправляю в ТГ: '{message}'")

    payload = {"chat_id": TG_CHAT_ID,
               "text": message}

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(url, json=payload)

            logger.info(f"Ответ Telegram: {resp.text}")

        except Exception as e:
            logger.error(f"Ошибка телеграм: {e}")


async def send_email(to_email: str, amount: float, items: list):
    if not SMTP_USER:
        logger.warning("Email настройки не найдены!")
        return

    message = EmailMessage()
    message["to"] = to_email
    message["from"] = SMTP_USER
    message["subject"] = f"Ваш заказ на сумму ${amount} успешно оплачен"

    items_html = ""
    for item in items:
        items_html += f"<li>Товар: {item['product_name']}: {item['quantity']} шт.</li>"

    html_content = f"""
        <html>
            <body>
                <h2 style="color: #2E86C1;">Спасибо за покупку! 🍎</h2>
                <p>Мы получили ваш платеж.</p>
                <hr>
                <h3>Детали заказа:</h3>
                <ul>
                    {items_html}
                </ul>
                <p><b>Итого оплачено:</b> ${amount}</p>
                <hr>
                <p style="color: gray;">С уважением, Fruit Shop Bot</p>
            </body>
        </html>
        """

    message.set_content(html_content, subtype='html')

    try:
        await aiosmtplib.send(
            message,
            hostname=SMTP_HOST,
            port=SMTP_PORT,
            username=SMTP_USER,
            password=SMTP_PASSWORD,
            use_tls=True
        )
        logger.info(f"📧 Письмо успешно отправлено на {to_email}!")

    except Exception as e:
        logger.error(f"Ошибка отправки Email: {e}")


async def process_message(message: aio_pika.IncomingMessage):
    async with message.process():
        body = message.body.decode('utf-8')
        logger.info(f"[V] Уведомление {body}")

        try:
            data = json.loads(body)
            email = data.get("email", "unknown@gmail.com")
            amount = data.get("total_amount", 0)
            items = data.get("items", [])

            item_count = sum(item["quantity"] for item in items)
            tg_text = (
                f"НОВАЯ ПРОДАЖА!\n"
                f"Клиент: {email}\n"
                f"Сумма: ${amount}\n"
                f"Товаров: {item_count} шт"
            )

            logger.info(f"Готовлю отправку в ТГ: {tg_text}")

            await asyncio.gather(
                send_telegram(tg_text),
                send_email(email, amount, items)
            )

        except Exception as e:
            logger.error(f"Ошибка обработки: {e}")


async def start_consuming():
    while True:
        try:
            logger.info("Подключение к RabbitMQ...")
            connection = await aio_pika.connect_robust(RABBITMQ_URL)
            channel = await connection.channel()

            exchange = await channel.declare_exchange("fruit_events", aio_pika.ExchangeType.FANOUT)
            queue = await channel.declare_queue("notification_queue", durable=True)
            await queue.bind(exchange)

            logger.info(" [*] Жду сообщений для отправки почты и ТГ...")
            await queue.consume(process_message)
            await asyncio.Future()

        except Exception as e:
            logger.warning(f"RabbitMQ Error: {e}. Retry 5s...")
            await asyncio.sleep(5)