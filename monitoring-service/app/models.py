import uuid
from sqlalchemy import Column, DateTime, Float, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class DeviceReplica(Base):
    """Read-only local copy of devices, populated via RabbitMQ sync"""

    __tablename__ = "devices_replica"

    id = Column(UUID(as_uuid=True), primary_key=True)
    user_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    name = Column(String(100), nullable=True)
    max_consumption = Column(Float, nullable=True)


class Measurement(Base):
    """Stores raw 10-minute readings."""

    __tablename__ = "measurements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    measurement_value = Column(Float, nullable=False)

    __table_args__ = (
        UniqueConstraint("device_id", "timestamp", name="uq_measurement_device_ts"),
    )


class HourlyConsumption(Base):
    """Aggregated hourly energy consumption (kWh) per device."""

    __tablename__ = "hourly_consumption"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    hour_timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    total_consumption = Column(Float, nullable=False, default=0.0)

    __table_args__ = (
        UniqueConstraint("device_id", "hour_timestamp", name="uq_hourly_device_hour"),
    )
