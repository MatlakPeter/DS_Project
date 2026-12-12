from datetime import date
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class HourlyPointDTO(BaseModel):
    """One hour bucket on the daily consumption chart"""

    hour: int
    energy_kwh: float


class DailyConsumptionDTO(BaseModel):
    """Full 24-hour energy consumption profile for a single device and day."""

    device_id: UUID
    date: date
    hourly_consumption: list[HourlyPointDTO]
    

class DeviceReplicaDTO(BaseModel):
    """Synced device stored in monitoring-db"""

    id: UUID
    user_id: UUID | None
    name: str | None
    max_consumption: float | None

    model_config = ConfigDict(from_attributes=True)
