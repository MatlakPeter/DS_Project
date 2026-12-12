import uuid
import enum
from sqlalchemy import Column, String, Enum
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    CLIENT = "CLIENT"


class Credential(Base):
    """ORM entity: stores login credentials in auth-db"""

    __tablename__ = "credentials"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4) # Matches the user's ID in user-service
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False) # Dont store the actual password for safety reasons
    role = Column(Enum(UserRole), nullable=False, default=UserRole.CLIENT)
