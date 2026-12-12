from datetime import date, datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DeviceReplica, HourlyConsumption
from app.schemas import DailyConsumptionDTO, DeviceReplicaDTO, HourlyPointDTO

router = APIRouter(prefix="/api/monitoring", tags=["Monitoring"])


def require_admin(x_user_role: str | None = Header(default=None)):
    """Dependency to block non-admin users."""
    if x_user_role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required",
        )
    return x_user_role


@router.get("/health", summary="Service health check")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"service": "monitoring-service", "status": "up"}


@router.get(
    "/consumption",
    response_model=DailyConsumptionDTO,
    summary="Get hourly energy consumption (0..23) for a device on a given day",
    responses={
        401: {"description": "Missing X-User-Id header"},
        403: {"description": "Client does not own this device"},
    },
)
def get_daily_consumption(
    device_id: UUID = Query(..., description="Target smart meter UUID"),
    target_date: date = Query(..., alias="date", description="Day in YYYY-MM-DD format"),
    x_user_id: UUID | None = Header(default=None),
    x_user_role: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if x_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-User-Id header (requests must come through the gateway)",
        )

    # Clients can only query devices assigned to them (admins can inspect any device)
    if x_user_role != "ADMIN":
        replica = db.get(DeviceReplica, device_id)
        if replica is None or replica.user_id != x_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this device's consumption data",
            )

    day_start = datetime(target_date.year, target_date.month, target_date.day, tzinfo=timezone.utc)
    day_end = day_start + timedelta(days=1)

    stmt = (
        select(HourlyConsumption)
        .where(
            HourlyConsumption.device_id == device_id,
            HourlyConsumption.hour_timestamp >= day_start,
            HourlyConsumption.hour_timestamp < day_end,
        )
        .order_by(HourlyConsumption.hour_timestamp)
    )
    rows = db.scalars(stmt).all()

    totals_by_hour = {row.hour_timestamp.hour: round(row.total_consumption, 4) for row in rows}
    hourly_points = [
        HourlyPointDTO(hour=h, energy_kwh=totals_by_hour.get(h, 0.0))
        for h in range(24)
    ]

    return DailyConsumptionDTO(
        device_id=device_id,
        date=target_date,
        hourly_consumption=hourly_points,
    )


@router.get(
    "/devices",
    response_model=list[DeviceReplicaDTO],
    summary="List synced devices stored in monitoring-db (Admin only)",
    dependencies=[Depends(require_admin)],
)
def list_synced_devices(db: Session = Depends(get_db)):
    stmt = select(DeviceReplica).order_by(DeviceReplica.name)
    return db.scalars(stmt).all()
