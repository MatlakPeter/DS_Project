from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from app.models import UserRole


class UserCreateDTO(BaseModel):
    """Body of POST /api/users"""

    id: UUID | None = Field(default=None, description="Optional UUID to sync with auth-service")
    username: str = Field(min_length=3, max_length=50, examples=["john_doe"])
    name: str = Field(min_length=1, max_length=100, examples=["John Doe"])
    email: str | None = Field(default=None, max_length=100, examples=["john@example.com"])
    address: str | None = Field(default=None, max_length=255, examples=["Str. Memorandumului 28, Cluj-Napoca"])
    role: UserRole = Field(default=UserRole.CLIENT, examples=["CLIENT"])


class UserUpdateDTO(BaseModel):
    """Body of PUT /api/users/{user_id}"""

    username: str = Field(min_length=3, max_length=50, examples=["john_doe"])
    name: str = Field(min_length=1, max_length=100, examples=["John Doe"])
    email: str | None = Field(default=None, max_length=100, examples=["john@example.com"])
    address: str | None = Field(default=None, max_length=255, examples=["Str. Memorandumului 28, Cluj-Napoca"])
    role: UserRole = Field(default=UserRole.CLIENT, examples=["CLIENT"])


class UserDTO(BaseModel):
    """What the API returns"""

    id: UUID
    username: str
    name: str
    email: str | None
    address: str | None
    role: UserRole

    model_config = ConfigDict(from_attributes=True)
