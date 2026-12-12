import argparse
import json
import math
import random
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID

import pika


HOURLY_PROFILE = [
    0.50,  # 00:00
    0.45,  # 01:00
    0.42,  # 02:00
    0.40,  # 03:00
    0.42,  # 04:00
    0.50,  # 05:00
    0.75,  # 06:00
    1.10,  # 07:00
    1.20,  # 08:00
    1.00,  # 09:00
    0.85,  # 10:00
    0.80,  # 11:00
    0.90,  # 12:00
    0.88,  # 13:00
    0.82,  # 14:00
    0.85,  # 15:00
    1.00,  # 16:00
    1.30,  # 17:00
    1.65,  # 18:00
    1.85,  # 19:00
    1.80,  # 20:00
    1.55,  # 21:00
    1.15,  # 22:00
    0.75,  # 23:00
]


def load_config(config_path: Path) -> dict:
    if not config_path.exists():
        return {}
    with config_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def compute_measurement(ts: datetime, base_load: float, prev_drift: float) -> tuple[float, float]:
    """
    Computes a realistic 10-minute energy consumption reading (in kWh).
    Smoothly interpolates the hourly curve and adds small random fluctuations.
    """
    hour = ts.hour
    next_hour = (hour + 1) % 24
    fraction = ts.minute / 60.0

    # Smooth linear interpolation between current hour and next hour multiplier
    multiplier = HOURLY_PROFILE[hour] * (1.0 - fraction) + HOURLY_PROFILE[next_hour] * fraction

    # Small bounded random walk so consecutive 10-min intervals fluctuate naturally
    drift = max(-0.12, min(0.12, prev_drift * 0.6 + random.uniform(-0.06, 0.06)))
    noise = random.gauss(0.0, 0.03)

    # Occasional minor appliance spike (e.g., kettle, microwave)
    spike = random.uniform(0.05, 0.15) if random.random() < 0.08 else 0.0

    value = base_load * (multiplier + drift + noise) + spike
    value = max(0.02, round(value, 4))
    return value, drift


def parse_start_time(day_str: str | None) -> datetime:
    if day_str:
        dt = datetime.strptime(day_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        return dt
    now = datetime.now(timezone.utc)
    floored_minute = (now.minute // 10) * 10
    return now.replace(minute=floored_minute, second=0, microsecond=0)


def connect_rabbitmq(host: str, port: int, user: str, password: str, queue_name: str):
    credentials = pika.PlainCredentials(user, password)
    params = pika.ConnectionParameters(
        host=host,
        port=port,
        credentials=credentials,
        heartbeat=60,
        blocked_connection_timeout=30,
    )
    connection = pika.BlockingConnection(params)
    channel = connection.channel()

    # Durable queue + publisher confirms for reliable delivery
    channel.queue_declare(queue=queue_name, durable=True)
    channel.confirm_delivery()
    return connection, channel


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Smart Meter Device Data Simulator (publishes 10-minute readings to RabbitMQ)"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path(__file__).parent / "config.json",
        help="Path to JSON configuration file (default: config.json)",
    )
    parser.add_argument("--device-id", type=str, help="Override device UUID from config.json")
    parser.add_argument(
        "--interval",
        type=float,
        default=600.0,
        help="Real-time seconds between publishes (default: 600s = 10 min; use e.g. 1 or 0.1 for demo)",
    )
    parser.add_argument(
        "--day",
        type=str,
        default=None,
        help="Optional UTC date YYYY-MM-DD to start simulating from 00:00:00Z (great for filling a day's chart)",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=0,
        help="Number of 10-minute readings to send (0 = run indefinitely; 144 = full 24 hours)",
    )
    args = parser.parse_args()

    cfg = load_config(args.config)
    raw_device_id = args.device_id or cfg.get("device_id")
    if not raw_device_id:
        sys.exit("Error: device_id must be provided via config.json or --device-id")

    try:
        device_id = str(UUID(raw_device_id))
    except ValueError:
        sys.exit(f"Error: '{raw_device_id}' is not a valid UUID")

    host = cfg.get("rabbitmq_host", "localhost")
    port = int(cfg.get("rabbitmq_port", 5672))
    user = cfg.get("rabbitmq_user", "user")
    password = cfg.get("rabbitmq_pass", "pass")
    queue_name = cfg.get("queue_name", "sensor.data.queue")

    # Random base load per meter (kWh per 10-minute interval, ~0.15-0.30 kWh => ~0.9-1.8 kW avg)
    base_load = round(random.uniform(0.15, 0.30), 4)
    sim_time = parse_start_time(args.day)
    drift = 0.0

    print(f"=== Device Data Simulator ===")
    print(f"Device ID       : {device_id}")
    print(f"Random base load: {base_load} kWh / 10-min")
    print(f"RabbitMQ        : {host}:{port} -> queue '{queue_name}'")
    print(f"Start timestamp : {sim_time.isoformat()}")
    print(f"Publish interval: {args.interval}s (each step = +10 simulated minutes)")
    if args.count > 0:
        print(f"Total readings  : {args.count}")
    print("Press Ctrl+C to stop.\n")

    connection = None
    sent = 0
    try:
        connection, channel = connect_rabbitmq(host, port, user, password, queue_name)

        while args.count == 0 or sent < args.count:
            value, drift = compute_measurement(sim_time, base_load, drift)
            payload = {
                "timestamp": sim_time.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "device_id": device_id,
                "measurement_value": value,
            }
            body = json.dumps(payload).encode("utf-8")

            channel.basic_publish(
                exchange="",
                routing_key=queue_name,
                body=body,
                properties=pika.BasicProperties(
                    content_type="application/json",
                    delivery_mode=pika.DeliveryMode.Persistent,
                ),
                mandatory=True,
            )
            sent += 1
            print(f"[{sent}] Sent & confirmed -> {payload}")

            sim_time += timedelta(minutes=10)

            if args.count == 0 or sent < args.count:
                time.sleep(args.interval)

        print(f"\nFinished sending {sent} measurements.")
    except KeyboardInterrupt:
        print(f"\nSimulator stopped by user after {sent} measurements.")
    except pika.exceptions.AMQPError as exc:
        sys.exit(f"RabbitMQ error: {exc}")
    finally:
        if connection and connection.is_open:
            connection.close()


if __name__ == "__main__":
    main()
