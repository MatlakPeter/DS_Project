from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class DeviceCreateDTO(BaseModel):
    """Body of POST /api/devices."""

    name: str = Field(min_length=1, max_length=100, examples=["Living room meter"])
    description: str | None = Field(default=None, max_length=255)
    manufacturer: str | None = Field(default=None, max_length=100)
    address: str | None = Field(default=None, max_length=255)
    max_consumption: float = Field(gt=0, description="Maximum allowed consumption in kWh")


class DeviceUpdateDTO(DeviceCreateDTO):
    """Body of PUT /api/devices/{id}."""


class AssignDTO(BaseModel):
    """Body of PUT /api/devices/{id}/assign."""

    user_id: UUID


class DeviceDTO(BaseModel):
    """What the API returns."""

    id: UUID
    name: str
    description: str | None
    manufacturer: str | None
    address: str | None
    max_consumption: float
    user_id: UUID | None

    model_config = ConfigDict(from_attributes=True)

class UserReplicaDTO(BaseModel):
    id: UUID
    username: str
