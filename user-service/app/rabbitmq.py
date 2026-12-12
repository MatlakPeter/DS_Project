import json
import logging
import os
from uuid import UUID

import pika

logger = logging.getLogger("user.rabbitmq")

RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "rabbitmq")
RABBITMQ_PORT = int(os.getenv("RABBITMQ_PORT", "5672"))
RABBITMQ_USER = os.getenv("RABBITMQ_USER", "user")
RABBITMQ_PASS = os.getenv("RABBITMQ_PASS", "pass")
SYNC_EXCHANGE_NAME = os.getenv("SYNC_EXCHANGE_NAME", "sync.exchange")


def publish_user_event(
    routing_key: str,
    event_type: str,
    user_id: UUID,
    username: str | None = None,
    role: str | None = None,
) -> None:
    """Publishes a user synchronization event to the topic exchange."""
    payload = {
        "event": event_type,
        "id": str(user_id),
        "username": username,
        "role": role,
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
        logger.error("[RabbitMQ] Failed to publish %s for user %s: %s", routing_key, user_id, exc)
    finally:
        if connection and connection.is_open:
            connection.close()
