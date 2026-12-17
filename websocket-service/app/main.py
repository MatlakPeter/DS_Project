import asyncio
import json
import logging
import os
import time
from contextlib import asynccontextmanager

import aio_pika
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from app.auth import verify_jwt
from app.manager import ConnectionManager

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("websocket")

QUEUE_NAME = os.getenv("NOTIFICATION_QUEUE_NAME", "notification.queue")
CHAT_QUEUE = os.getenv("CHAT_QUEUE_NAME", "chat.inbound.queue")
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost,http://127.0.0.1").split(",")

manager = ConnectionManager()


async def handle_notification(message: aio_pika.abc.AbstractIncomingMessage) -> None:
    # Acks on success; a malformed message is rejected and not requeued
    async with message.process(requeue=False):
        payload = json.loads(message.body)
        if "to_role" in payload:
            role = payload.pop("to_role")
            delivered = await manager.send_to_role(role, payload)
            logger.info("Message for role=%s delivered to %d socket(s)", role, delivered)
        else:
            user_id = str(payload.pop("user_id"))
            delivered = await manager.send_to_user(user_id, payload)
            logger.info("Notification for user=%s delivered to %d socket(s)", user_id, delivered)


@asynccontextmanager
async def lifespan(app: FastAPI):
    connection = await aio_pika.connect_robust(
        host=os.getenv("RABBITMQ_HOST", "rabbitmq"),
        port=int(os.getenv("RABBITMQ_PORT", "5672")),
        login=os.environ["RABBITMQ_USER"],
        password=os.environ["RABBITMQ_PASS"],
    )
    channel = await connection.channel()
    await channel.set_qos(prefetch_count=10)
    await channel.declare_queue(CHAT_QUEUE, durable=True)
    app.state.channel = channel
    queue = await channel.declare_queue(QUEUE_NAME, durable=True)
    await queue.consume(handle_notification)
    yield
    await connection.close()


app = FastAPI(title="WebSocket Microservice", lifespan=lifespan)


@app.websocket("/api/ws")
async def websocket_endpoint(socket: WebSocket):
    origin = socket.headers.get("origin")
    if origin and origin not in ALLOWED_ORIGINS:
        await socket.close(code=1008)
        return
    await socket.accept()

    # The first message must be {"token": "..."}
    try:
        first = await asyncio.wait_for(socket.receive_json(), timeout=5)
        claims = verify_jwt(first["token"])
    except WebSocketDisconnect:
        return
    except TimeoutError:
        await socket.close(code=1008)
        return
    except Exception:
        await socket.close(code=4401)
        return

    user_id = claims["sub"]
    role = claims.get("role")
    manager.add(user_id, role, socket)
    try:
        await socket.send_json({"type": "connected"})
        last_sent = 0.0
        async with asyncio.timeout(claims["exp"] - time.time()):
            while True:
                raw = await socket.receive_text()
                try:
                    data = json.loads(raw)
                    text = data["text"].strip()
                    is_chat = data["type"] == "chat" and 0 < len(text) <= 500
                except (ValueError, KeyError, AttributeError, TypeError):
                    continue
                if not is_chat or time.monotonic() - last_sent < 1:  # at most 1 message/second
                    continue
                last_sent = time.monotonic()
                payload = {"user_id": user_id, "username": claims.get("username"), "role": role, "text": text}
                if role == "ADMIN":
                    payload["to_user_id"] = data.get("to_user_id")
                    if not isinstance(payload["to_user_id"], str):
                        continue
                else:
                    payload["target"] = "admin" if data.get("target") == "admin" else "bot"
                body = json.dumps(payload).encode()
                await socket.app.state.channel.default_exchange.publish(
                    aio_pika.Message(body, delivery_mode=aio_pika.DeliveryMode.PERSISTENT),
                    routing_key=CHAT_QUEUE,
                )
    except TimeoutError:
        await socket.close(code=4401)
    except WebSocketDisconnect:
        pass
    finally:
        manager.remove(user_id, role, socket)
