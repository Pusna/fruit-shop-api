import logging
import httpx
import stripe
from fastapi import FastAPI, HTTPException, Request, Header
from fastapi.responses import RedirectResponse
from contextlib import asynccontextmanager
import os
from producer import send_to_rabbitmq, init_rabbit, close_rabbit
from schemas import OrderItem, PaymentRequest


stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

ENDPOINT_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET")

logger = logging.getLogger("PaymentAPI")
INVENTORY_URL = "http://fruit_inventory:8000"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_rabbit()
    yield
    await close_rabbit()


app = FastAPI(title="Payment Service", lifespan=lifespan)


@app.post("/create-checkout-session")
async def create_checkout_session(payment: PaymentRequest):
    line_items = []
    metadata_items = []

    async with httpx.AsyncClient() as client:
        for item in payment.items:
            resp = await client.get(f"{INVENTORY_URL}/products/{item.product_id}")
            if resp.status_code == 404:
                raise HTTPException(400, f"Товар {item.product_id} не найден")

            product_data = resp.json()
            if product_data['quantity'] < item.quantity:
                raise HTTPException(400, f"Мало товара {product_data['name']}")

            line_items.append({
                'price_data': {
                    'currency': 'usd',
                    'product_data': {
                        'name': product_data['name'],
                    },
                    'unit_amount': int(product_data['price'] * 100),
                },
                'quantity': item.quantity,
            })

            safe_name = product_data['name'].replace(":", "").replace(",", "")

            metadata_items.append(f"{item.product_id}:{item.quantity}:{safe_name}")

    try:
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=line_items,
            mode='payment',

            payment_intent_data={"setup_future_usage": "on_session"},

            success_url=os.getenv("DOMAIN") + "/success",
            cancel_url=os.getenv("DOMAIN") + "/cancel",

            metadata={
                "order_items": ",".join(metadata_items)
            }
        )
        return {"checkout_url": session.url}
    except Exception as e:
        logger.error(f"Stripe Error: {e}")
        raise HTTPException(500, "Ошибка платежной системы")


@app.post("/webhook")
async def stripe_webhook(request: Request, stripe_signature: str = Header(None)):
    payload = await request.body()

    try:
        event = stripe.Webhook.construct_event(
            payload, stripe_signature, ENDPOINT_SECRET
        )
    except ValueError as e:
        raise HTTPException(400, "Invalid payload")
    except stripe.error.SignatureVerificationError as e:
        raise HTTPException(400, "Invalid signature")

    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']

        logger.info(f"🕵️‍♂️ STRIPE SESSION RAW: {session.get('amount_total')}")

        customer_email = session.get("customer_details", {}).get("email")
        total_amount = session.get("amount_total", 0) / 100.0
        items_str = session.get("metadata", {}).get("order_items", "")

        logger.info(f"Оплата от {customer_email} на сумму ${total_amount}!")


        if items_str:
            parsed_items = []
            for pair in items_str.split(","):
                parts = pair.split(":")

                p_id = int(parts[0])
                qty = int(parts[1])

                p_name = parts[2] if len(parts) > 2 else "Unknown product"

                parsed_items.append({
                    "product_id": p_id,
                    "quantity": qty,
                    "product_name": p_name
                })

            message_data = {
                "email": customer_email,
                "total_amount": total_amount,
                "items": parsed_items
            }

            from producer import send_to_rabbitmq

            await send_to_rabbitmq(message_data)

    return {"status": "success"}