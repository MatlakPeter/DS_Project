import json
import logging
import os
import threading
import time
from uuid import UUID

import pika
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database import SessionLocal
from app.models import DeviceReplica

logger = logging.getLogger("monitoring.sync")

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "user")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "pass")
SYNC_EXCHANGE_NAME = os.getenv("SYNC_EXCHANGE_NAME", "sync.exchange")
MONITORING_SYNC_QUEUE_NAME = os.getenv("MONITORING_SYNC_QUEUE_NAME", "monitoring.sync.queue")


def apply_monitoring_sync_event(payload: dict) -> None:
    """Keeps monitoring-db.devices_replica synchronized with device and user events."""
    event = payload["event"]
    entity_id = UUID(str(payload["id"]))

    db = SessionLocal()
    try:
        if event in ("DEVICE_CREATED", "DEVICE_UPDATED", "DEVICE_ASSIGNED", "DEVICE_UNASSIGNED"):
            raw_uid = payload.get("user_id")
            user_id = UUID(str(raw_uid)) if raw_uid else None
            name = payload.get("name")
            max_consumption = payload.get("max_consumption")

            stmt = (
                pg_insert(DeviceReplica)
                .values(
                    id=entity_id,
                    user_id=user_id,
                    name=name,
                    max_consumption=max_consumption,
                )
                .on_conflict_do_update(
                    index_elements=[DeviceReplica.id],
                    set_={
                        "user_id": user_id,
                        "name": name,
                        "max_consumption": max_consumption,
                    },
                )
            )
            db.execute(stmt)
            db.commit()
        elif event == "DEVICE_DELETED":
            replica = db.get(DeviceReplica, entity_id)
            if replica is not None:
                db.delete(replica)
                db.commit()
        elif event == "USER_DELETED":
            # Mirror device-db's ON DELETE SET NULL so a deleted user loses ownership here too
            db.execute(
                update(DeviceReplica)
                .where(DeviceReplica.user_id == entity_id)
                .values(user_id=None)
            )
            db.commit()
        else:
            logger.warning("[MonitoringSync] Ignored unknown event type: %s", event)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


class DeviceSyncConsumer:
    """Consumes device.# and user.deleted events from sync.exchange"""

    def __init__(self) -> None:
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="device-sync-consumer", daemon=True)
        self._thread.start()
        logger.info("DeviceSyncConsumer background thread started.")

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        logger.info("DeviceSyncConsumer background thread stopped.")

    def _on_message(self, channel, method, properties, body: bytes) -> None:
        raw_text = body.decode("utf-8", errors="replace")
        logger.info("[RabbitMQ] Received monitoring sync (%s): %s", method.routing_key, raw_text)

        try:
            payload = json.loads(raw_text)
            if not isinstance(payload, dict):
                raise ValueError("Payload must be a JSON object")
            apply_monitoring_sync_event(payload)
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            logger.error("[MonitoringSync] Malformed sync message rejected (no requeue): %s | error=%s", raw_text, exc)
            channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            return
        except Exception as exc:
            logger.exception("[MonitoringSync] Transient DB error; requeuing: %s", exc)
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
                channel.queue_declare(queue=MONITORING_SYNC_QUEUE_NAME, durable=True)
                channel.queue_bind(
                    exchange=SYNC_EXCHANGE_NAME,
                    queue=MONITORING_SYNC_QUEUE_NAME,
                    routing_key="device.#",
                )
                channel.queue_bind(
                    exchange=SYNC_EXCHANGE_NAME,
                    queue=MONITORING_SYNC_QUEUE_NAME,
                    routing_key="user.deleted",
                )
                channel.basic_qos(prefetch_count=1)
                channel.basic_consume(
                    queue=MONITORING_SYNC_QUEUE_NAME,
                    on_message_callback=self._on_message,
                    auto_ack=False,
                )
                logger.info(
                    "Connected to RabbitMQ (%s:%s), consuming '%s' bound to '%s' (device.#, user.deleted)",
                    RABBITMQ_HOST,
                    RABBITMQ_PORT,
                    MONITORING_SYNC_QUEUE_NAME,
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
