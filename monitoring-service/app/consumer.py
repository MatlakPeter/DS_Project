import json
import logging
import os
import threading
import time
import uuid
from datetime import datetime, timezone
from uuid import UUID

import pika
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database import SessionLocal
from app.models import DeviceReplica, HourlyConsumption, Measurement

logger = logging.getLogger("monitoring.consumer")

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "user")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "pass")
SENSOR_QUEUE_NAME = os.getenv("SENSOR_QUEUE_NAME", "sensor.data.queue")
NOTIFICATION_QUEUE_NAME = os.getenv("NOTIFICATION_QUEUE_NAME", "notification.queue")


def parse_timestamp(raw_ts) -> datetime:
    """Accepts int, floar, or string and returns UTC datetime."""
    if isinstance(raw_ts, (int, float)):
        seconds = raw_ts / 1000.0 if raw_ts > 1e11 else float(raw_ts)
        return datetime.fromtimestamp(seconds, tz=timezone.utc)
    if isinstance(raw_ts, str):
        dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    raise ValueError(f"Unsupported timestamp format: {raw_ts!r}")


def process_measurement(payload: dict) -> tuple[UUID, datetime, float, bool, dict | None]:
    """
    Validates and persists one sensor reading atomically.
    Returns (device_id, hour_timestamp, value, was_duplicate).
    """
    device_id = UUID(str(payload["device_id"]))
    ts = parse_timestamp(payload["timestamp"])
    value = float(payload["measurement_value"])
    if value < 0:
        raise ValueError("measurement_value cannot be negative")

    hour_ts = ts.replace(minute=0, second=0, microsecond=0)

    db = SessionLocal()
    try:
        # 1. Record raw measurement atomically. Skip if this exact (device_id, timestamp) was already processed
        meas_stmt = (
            pg_insert(Measurement)
            .values(
                id=uuid.uuid4(),
                device_id=device_id,
                timestamp=ts,
                measurement_value=value,
            )
            .on_conflict_do_nothing(constraint="uq_measurement_device_ts")
        )
        res = db.execute(meas_stmt)
        if res.rowcount == 0:
            db.commit()
            return device_id, hour_ts, value, True, None

        # 2. Add value into the corresponding hourly total in the same DB transaction
        hourly_stmt = (
            pg_insert(HourlyConsumption)
            .values(
                id=uuid.uuid4(),
                device_id=device_id,
                hour_timestamp=hour_ts,
                total_consumption=value,
            )
            .on_conflict_do_update(
                constraint="uq_hourly_device_hour",
                set_={
                    "total_consumption": HourlyConsumption.total_consumption + value
                },
            )
        )
        new_total = db.execute(
            hourly_stmt.returning(HourlyConsumption.total_consumption)
        ).scalar_one()

        # Alert only when THIS reading crosses the limit: one alert per device per hour
        alert = None
        device = db.get(DeviceReplica, device_id)
        if (
            device
            and device.user_id
            and device.max_consumption is not None
            and new_total - value <= device.max_consumption < new_total
        ):
            alert = {
                "user_id": str(device.user_id),
                "type": "overconsumption",
                "device_id": str(device_id),
                "message": (
                    f"Device '{device.name}' exceeded its limit of {device.max_consumption:.2f} kWh "
                    f"for the hour starting {hour_ts:%H:%M} UTC (now {new_total:.2f} kWh)."
                ),
            }
        db.commit()
        return device_id, hour_ts, value, False, alert
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


class SensorDataConsumer:
    """Background RabbitMQ consumer thread (with automatic reconnect and manual ACKs)."""

    def __init__(self) -> None:
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="sensor-consumer", daemon=True)
        self._thread.start()
        logger.info("SensorDataConsumer background thread started.")

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        logger.info("SensorDataConsumer background thread stopped.")

    def _on_message(self, channel, method, properties, body: bytes) -> None:
        raw_text = body.decode("utf-8", errors="replace")
        logger.info("[RabbitMQ] Received sensor message: %s", raw_text)

        try:
            payload = json.loads(raw_text)
            if not isinstance(payload, dict):
                raise ValueError("Payload must be a JSON object")
            device_id, hour_ts, value, is_dup, alert = process_measurement(payload)
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            # Permanent payload error -> reject without requeue to prevent poison-message loops
            logger.error("[RabbitMQ] Malformed message rejected (no requeue): %s | error=%s", raw_text, exc)
            channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            return
        except Exception as exc:
            # Transient DB/runtime error -> requeue for retry
            logger.exception("[RabbitMQ] Transient error processing message; requeuing: %s", exc)
            channel.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
            time.sleep(1)
            return

        if is_dup:
            logger.info("[Monitoring] Duplicate measurement skipped for device=%s hour=%s", device_id, hour_ts.isoformat())
        else:
            logger.info(
                "[Monitoring] Aggregated +%.4f kWh for device=%s into hour=%s",
                value,
                device_id,
                hour_ts.isoformat(),
            )

        if alert:
            try:
                channel.basic_publish(
                    exchange="",
                    routing_key=NOTIFICATION_QUEUE_NAME,
                    body=json.dumps(alert),
                    properties=pika.BasicProperties(delivery_mode=2),
                )
                logger.info("[Monitoring] Overconsumption alert sent: %s", alert["message"])
            except Exception:
                logger.exception("Could not publish overconsumption alert")

        # Manual ACK only after DB commit succeeds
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

                # Durable queue so queued telemetry survives broker restarts
                channel.queue_declare(queue=SENSOR_QUEUE_NAME, durable=True)
                channel.queue_declare(queue=NOTIFICATION_QUEUE_NAME, durable=True)
                # Process one unacknowledged message at a time
                channel.basic_qos(prefetch_count=1)
                channel.basic_consume(
                    queue=SENSOR_QUEUE_NAME,
                    on_message_callback=self._on_message,
                    auto_ack=False,
                )
                logger.info("Connected to RabbitMQ (%s:%s), listening on queue '%s'", RABBITMQ_HOST, RABBITMQ_PORT, SENSOR_QUEUE_NAME)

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
