from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Device, UserReplica
from app.rabbitmq import publish_device_event
from app.schemas import AssignDTO, DeviceCreateDTO, DeviceDTO, DeviceUpdateDTO

router = APIRouter(prefix="/api/devices", tags=["Devices"])

NOT_FOUND = {404: {"description": "Device not found"}}


def require_admin(x_user_role: str | None = Header(default=None)):
    """Dependency to block non-admin users"""
    if x_user_role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required"
        )
    return x_user_role


def get_device_or_404(db: Session, device_id: UUID) -> Device:
    device = db.get(Device, device_id)  # SELECT ... WHERE id = device_id
    if device is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Device not found")
    return device


@router.get("/health", summary="Service health check")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))  # really talks to the database
    return {"service": "device-service", "status": "up"}


@router.post(
    "",
    response_model=DeviceDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Create a device",
    dependencies=[Depends(require_admin)],
)
def create_device(dto: DeviceCreateDTO, db: Session = Depends(get_db)):
    device = Device(**dto.model_dump())
    db.add(device)
    db.commit()
    db.refresh(device)
    publish_device_event("device.created", "DEVICE_CREATED", device=device)
    return device


@router.get(
    "",
    response_model=list[DeviceDTO],
    summary="List devices (optionally of one user)",
    dependencies=[Depends(require_admin)],
)
def list_devices(user_id: UUID | None = None, db: Session = Depends(get_db)):
    stmt = select(Device).order_by(Device.name)
    if user_id is not None:
        stmt = stmt.where(Device.user_id == user_id)
    return db.scalars(stmt).all()


@router.get(
    "/my",
    response_model=list[DeviceDTO],
    summary="List the devices of the logged-in user",
    responses={401: {"description": "Missing X-User-Id header"}},
)
def list_my_devices(
    x_user_id: UUID | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if x_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-User-Id header (requests must come through the gateway)",
        )
    stmt = select(Device).where(Device.user_id == x_user_id).order_by(Device.name)
    return db.scalars(stmt).all()


@router.get(
    "/{device_id}",
    response_model=DeviceDTO,
    summary="Get one device",
    responses=NOT_FOUND,
)
def get_device(device_id: UUID, db: Session = Depends(get_db)):
    return get_device_or_404(db, device_id)


@router.put(
    "/{device_id}",
    response_model=DeviceDTO,
    summary="Update a device",
    responses=NOT_FOUND,
    dependencies=[Depends(require_admin)],
)
def update_device(device_id: UUID, dto: DeviceUpdateDTO, db: Session = Depends(get_db)):
    device = get_device_or_404(db, device_id)
    for field, value in dto.model_dump().items():
        setattr(device, field, value)
    db.commit()
    db.refresh(device)
    publish_device_event("device.updated", "DEVICE_UPDATED", device=device)
    return device


@router.delete(
    "/{device_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a device",
    responses=NOT_FOUND,
    dependencies=[Depends(require_admin)],
)
def delete_device(device_id: UUID, db: Session = Depends(get_db)):
    device = get_device_or_404(db, device_id)
    db.delete(device)
    db.commit()
    publish_device_event("device.deleted", "DEVICE_DELETED", device_id=device_id)


@router.put(
    "/{device_id}/assign",
    response_model=DeviceDTO,
    summary="Assign a device to a user",
    responses=NOT_FOUND,
    dependencies=[Depends(require_admin)],
)
def assign_device(device_id: UUID, dto: AssignDTO, db: Session = Depends(get_db)):
    device = get_device_or_404(db, device_id)

    # Local DB lookup (instead of a slow HTTP call to user-service; before introducing the user replica table, we had to ask user-service if the user exists)
    if db.get(UserReplica, dto.user_id) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"User {dto.user_id} does not exist",
        )

    device.user_id = dto.user_id    
    db.commit()
    db.refresh(device)
    publish_device_event("device.assigned", "DEVICE_ASSIGNED", device=device)
    return device


@router.put(
    "/{device_id}/unassign",
    response_model=DeviceDTO,
    summary="Remove the user from a device",
    responses=NOT_FOUND,
    dependencies=[Depends(require_admin)],
)
def unassign_device(device_id: UUID, db: Session = Depends(get_db)):
    device = get_device_or_404(db, device_id)
    device.user_id = None
    db.commit()
    db.refresh(device)
    publish_device_event("device.unassigned", "DEVICE_UNASSIGNED", device=device)
    return device
