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
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost,http://127.0.0.1").split(",")

manager = ConnectionManager()


async def handle_notification(message: aio_pika.abc.AbstractIncomingMessage) -> None:
    # Acks on success; a malformed message is rejected and not requeued
    async with message.process(requeue=False):
        payload = json.loads(message.body)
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
    manager.add(user_id, socket)
    try:
        await socket.send_json({"type": "connected"})
        async with asyncio.timeout(claims["exp"] - time.time()):
            while True:
                await socket.receive_text()  # chat is handled here later
    except TimeoutError:
        await socket.close(code=4401)
    except WebSocketDisconnect:
        pass
    finally:
        manager.remove(user_id, socket)
