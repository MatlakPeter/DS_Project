import asyncio
import functools
import json
import logging
import os

import aio_pika

from app.rules import answer

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("support")

CHAT_QUEUE = os.getenv("CHAT_QUEUE_NAME", "chat.inbound.queue")
REPLY_QUEUE = os.getenv("NOTIFICATION_QUEUE_NAME", "notification.queue")


async def handle_chat(channel, message: aio_pika.abc.AbstractIncomingMessage) -> None:
    async with message.process(requeue=False):
        payload = json.loads(message.body)
        reply = {
            "user_id": payload["user_id"],
            "type": "chat",
            "sender": "bot",
            "message": answer(payload["text"]),
        }
        await channel.default_exchange.publish(
            aio_pika.Message(json.dumps(reply).encode(), delivery_mode=aio_pika.DeliveryMode.PERSISTENT),
            routing_key=REPLY_QUEUE,
        )
        logger.info("Answered user=%s", payload["user_id"])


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
