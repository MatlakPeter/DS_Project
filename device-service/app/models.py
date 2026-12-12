import uuid
from sqlalchemy import Column, String, Float, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base

class UserReplica(Base):
    """A read-only copy of the users, pushed here by the user-service."""
    __tablename__ = "users_replica"

    id = Column(UUID(as_uuid=True), primary_key=True)
    username = Column(String(50), nullable=False)


class Device(Base):
    """ORM entity: one instance of this class = one row of the 'devices' table."""

    __tablename__ = "devices"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    manufacturer = Column(String, nullable=True)
    address = Column(String, nullable=True)
    max_consumption = Column(Float, nullable=False)

    # Foreign Key inside device-db
    # ondelete="SET NULL" automatically unassigns devices if the replica user is deleted.
    user_id = Column(
        UUID(as_uuid=True), 
        ForeignKey("users_replica.id", ondelete="SET NULL"), 
        nullable=True, 
        index=True
    )