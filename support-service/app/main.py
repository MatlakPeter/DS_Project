import asyncio
import functools
import json
import logging
import os

import aio_pika

from app.llm import ask_llm
from app.rules import FALLBACK, answer

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("support")

CHAT_QUEUE = os.getenv("CHAT_QUEUE_NAME", "chat.inbound.queue")
REPLY_QUEUE = os.getenv("NOTIFICATION_QUEUE_NAME", "notification.queue")


async def route(payload: dict) -> dict:
    text = payload["text"]
    if payload["role"] == "ADMIN":  # admin -> one user
        return {"user_id": payload["to_user_id"], "type": "chat", "sender": "admin", "message": text}
    if payload.get("target") == "admin":  # user -> all connected admins
        return {
            "to_role": "ADMIN", "type": "chat", "sender": "user", "message": text,
            "from_user_id": payload["user_id"], "from_username": payload.get("username"),
        }
    # user -> bot: rules first, then the LLM, then a fixed fallback
    reply = answer(text) or await ask_llm(text) or FALLBACK
    return {"user_id": payload["user_id"], "type": "chat", "sender": "bot", "message": reply}


async def handle_chat(channel, message: aio_pika.abc.AbstractIncomingMessage) -> None:
    async with message.process(requeue=False):
        payload = json.loads(message.body)
        reply = await route(payload)
        await channel.default_exchange.publish(
            aio_pika.Message(json.dumps(reply).encode(), delivery_mode=aio_pika.DeliveryMode.PERSISTENT),
            routing_key=REPLY_QUEUE,
        )
        logger.info("Routed chat message from user=%s (%s)", payload["user_id"], payload["role"])


async def main() -> None:
    connection = await aio_pika.connect_robust(
        host=os.getenv("RABBITMQ_HOST", "rabbitmq"),
        port=int(os.getenv("RABBITMQ_PORT", "5672")),
        login=os.environ["RABBITMQ_USER"],
        password=os.environ["RABBITMQ_PASS"],
    )
    channel = await connection.channel()
    await channel.set_qos(prefetch_count=10)
    await channel.declare_queue(REPLY_QUEUE, durable=True)
    queue = await channel.declare_queue(CHAT_QUEUE, durable=True)
    await queue.consume(functools.partial(handle_chat, channel))
    logger.info("Listening on '%s'", CHAT_QUEUE)
    await asyncio.Future()  # run forever


if __name__ == "__main__":
    asyncio.run(main())
