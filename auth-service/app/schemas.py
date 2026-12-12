from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field
from app.models import UserRole


class RegisterDTO(BaseModel):
    """Body of POST /api/auth/register. Collects both credentials and profile info."""

    username: str = Field(min_length=3, max_length=50, examples=["john_doe"])
    password: str = Field(min_length=4, max_length=100, examples=["secret123"])
    name: str = Field(min_length=1, max_length=100, examples=["John Doe"])
    email: str | None = Field(default=None, max_length=100, examples=["john@example.com"])
    address: str | None = Field(default=None, max_length=255, examples=["Str. Memorandumului 28, Cluj-Napoca"])
    role: UserRole = Field(default=UserRole.CLIENT, examples=["CLIENT"])


class LoginDTO(BaseModel):
    """Body of POST /api/auth/login."""

    username: str = Field(examples=["john_doe"])
    password: str = Field(examples=["secret123"])


class TokenDTO(BaseModel):
    """Returned after successful login or registration."""

    access_token: str
    token_type: str = "bearer"
    user_id: UUID
    username: str
    role: UserRole


class CredentialDTO(BaseModel):
    """Safe representation of a credential (never exposes password_hash)."""

    id: UUID
    username: str
    role: UserRole

    model_config = ConfigDict(from_attributes=True)
