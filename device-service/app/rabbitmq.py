import json
import logging
import os
import threading
import time
from uuid import UUID

import pika
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database import SessionLocal
from app.models import Device, UserReplica

logger = logging.getLogger("device.rabbitmq")

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "user")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "pass")
SYNC_EXCHANGE_NAME = os.getenv("SYNC_EXCHANGE_NAME", "sync.exchange")
DEVICE_SYNC_QUEUE_NAME = os.getenv("DEVICE_SYNC_QUEUE_NAME", "device.sync.queue")


def publish_device_event(routing_key: str, event_type: str, device: Device | None = None, device_id: UUID | None = None) -> None:
    """Publishes a device synchronization event to the topic exchange."""
    target_id = device.id if device is not None else device_id
    payload = {
        "event": event_type,
        "id": str(target_id),
        "user_id": str(device.user_id) if (device is not None and device.user_id) else None,
        "name": device.name if device is not None else None,
        "max_consumption": device.max_consumption if device is not None else None,
    }
    body = json.dumps(payload).encode("utf-8")

    credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
    params = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials,
        blocked_connection_timeout=5,
    )

    connection = None
    try:
        connection = pika.BlockingConnection(params)
        channel = connection.channel()
        channel.exchange_declare(exchange=SYNC_EXCHANGE_NAME, exchange_type="topic", durable=True)
        channel.confirm_delivery()
        channel.basic_publish(
            exchange=SYNC_EXCHANGE_NAME,
            routing_key=routing_key,
            body=body,
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=pika.DeliveryMode.Persistent,
            ),
        )
        logger.info("[RabbitMQ] Published %s -> %s", routing_key, payload)
    except Exception as exc:
        logger.error("[RabbitMQ] Failed to publish %s for device %s: %s", routing_key, target_id, exc)
    finally:
        if connection and connection.is_open:
            connection.close()


def apply_user_sync_event(payload: dict) -> None:
    """Applies USER_CREATED, USER_UPDATED, or USER_DELETED to users_replica."""
    event = payload["event"]
    user_id = UUID(str(payload["id"]))

    db = SessionLocal()
    try:
        if event in ("USER_CREATED", "USER_UPDATED"):
            username = payload["username"]
            if not username:
                raise ValueError("Missing username for user upsert")
            stmt = (
                pg_insert(UserReplica)
                .values(id=user_id, username=username)
                .on_conflict_do_update(
                    index_elements=[UserReplica.id],
                    set_={"username": username},
                )
            )
            db.execute(stmt)
            db.commit()
        elif event == "USER_DELETED":
            replica = db.get(UserReplica, user_id)
            if replica is not None:
                db.delete(replica)
                db.commit()
        else:
            logger.warning("[UserSync] Ignored unknown event type: %s", event)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


class UserSyncConsumer:
    """Consumes user.# events from sync.exchange to keep device-db.users_replica in sync."""

    def __init__(self) -> None:
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="user-sync-consumer", daemon=True)
        self._thread.start()
        logger.info("UserSyncConsumer background thread started.")

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        logger.info("UserSyncConsumer background thread stopped.")

    def _on_message(self, channel, method, properties, body: bytes) -> None:
        raw_text = body.decode("utf-8", errors="replace")
        logger.info("[RabbitMQ] Received user sync (%s): %s", method.routing_key, raw_text)

        try:
            payload = json.loads(raw_text)
            if not isinstance(payload, dict):
                raise ValueError("Payload must be a JSON object")
            apply_user_sync_event(payload)
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            logger.error("[UserSync] Malformed sync message rejected (no requeue): %s | error=%s", raw_text, exc)
            channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            return
        except Exception as exc:
            logger.exception("[UserSync] Transient DB error; requeuing: %s", exc)
            channel.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
            time.sleep(1)
            return

        channel.basic_ack(delivery_tag=method.delivery_tag)

    def _run(self) -> None:
        credentials = pika.PlainCredentials(RABBITMQ_USER, RABBITMQ_PASS)
        params = pika.ConnectionParameters(
            host=RABBITMQ_HOST,
            port=RABBITMQ_PORT,
            credentials=credentials,
            heartbeat=60,
            blocked_connection_timeout=30,
        )

        while not self._stop_event.is_set():
            connection = None
            try:
                connection = pika.BlockingConnection(params)
                channel = connection.channel()

                channel.exchange_declare(exchange=SYNC_EXCHANGE_NAME, exchange_type="topic", durable=True)
                channel.queue_declare(queue=DEVICE_SYNC_QUEUE_NAME, durable=True)
                channel.queue_bind(
                    exchange=SYNC_EXCHANGE_NAME,
                    queue=DEVICE_SYNC_QUEUE_NAME,
                    routing_key="user.#",
                )
                channel.basic_qos(prefetch_count=1)
                channel.basic_consume(
                    queue=DEVICE_SYNC_QUEUE_NAME,
                    on_message_callback=self._on_message,
                    auto_ack=False,
                )
                logger.info(
                    "Connected to RabbitMQ (%s:%s), consuming '%s' bound to '%s' (user.#)",
                    RABBITMQ_HOST,
                    RABBITMQ_PORT,
                    DEVICE_SYNC_QUEUE_NAME,
                    SYNC_EXCHANGE_NAME,
                )

                while not self._stop_event.is_set() and connection.is_open:
                    connection.process_data_events(time_limit=1)
            except Exception as exc:
                logger.warning("RabbitMQ connection lost (%s). Reconnecting in 5 seconds...", exc)
                self._stop_event.wait(5)
            finally:
                if connection and connection.is_open:
                    try:
                        connection.close()
                    except Exception:
                        pass
