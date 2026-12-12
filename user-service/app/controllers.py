from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.rabbitmq import publish_user_event
from app.schemas import UserCreateDTO, UserDTO, UserUpdateDTO

router = APIRouter(prefix="/api/users", tags=["Users"])

NOT_FOUND = {404: {"description": "User not found"}}
CONFLICT = {409: {"description": "Username or email already exists"}}


def require_admin(x_user_role: str | None = Header(default=None)):
    """Dependency to block non-admin users."""
    if x_user_role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator privileges required",
        )
    return x_user_role


def get_user_or_404(db: Session, user_id: UUID) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.get("/health", summary="Service health check")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"service": "user-service", "status": "up"}


@router.get(
    "/me",
    response_model=UserDTO,
    summary="Get the profile of the currently logged-in user",
    responses={401: {"description": "Missing X-User-Id header"}, **NOT_FOUND},
)
def get_my_profile(
    x_user_id: UUID | None = Header(default=None),
    db: Session = Depends(get_db),
):
    if x_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing X-User-Id header (requests must come through the gateway)",
        )
    return get_user_or_404(db, x_user_id)


@router.post(
    "",
    response_model=UserDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Create a user profile",
    responses=CONFLICT,
    dependencies=[Depends(require_admin)],
)
def create_user(dto: UserCreateDTO, db: Session = Depends(get_db)):
    data = dto.model_dump(exclude_none=True)
    user = User(**data)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this username or email already exists",
        )
    db.refresh(user)
    publish_user_event(
        "user.created",
        "USER_CREATED",
        user_id=user.id,
        username=user.username,
        role=user.role.value,
    )
    return user


@router.get(
    "",
    response_model=list[UserDTO],
    summary="List all users",
    dependencies=[Depends(require_admin)],
)
def list_users(db: Session = Depends(get_db)):
    stmt = select(User).order_by(User.username)
    return db.scalars(stmt).all()


@router.get(
    "/{user_id}",
    response_model=UserDTO,
    summary="Get a single user by ID",
    responses=NOT_FOUND,
    dependencies=[Depends(require_admin)],
)
def get_user(user_id: UUID, db: Session = Depends(get_db)):
    return get_user_or_404(db, user_id)


@router.put(
    "/{user_id}",
    response_model=UserDTO,
    summary="Update a user profile",
    responses={**NOT_FOUND, **CONFLICT},
    dependencies=[Depends(require_admin)],
)
def update_user(user_id: UUID, dto: UserUpdateDTO, db: Session = Depends(get_db)):
    user = get_user_or_404(db, user_id)
    for field, value in dto.model_dump().items():
        setattr(user, field, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this username or email already exists:(",
        )
    db.refresh(user)
    publish_user_event(
        "user.updated",
        "USER_UPDATED",
        user_id=user.id,
        username=user.username,
        role=user.role.value,
    )
    return user


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a user and unassign their devices",
    responses=NOT_FOUND,
    dependencies=[Depends(require_admin)],
)
def delete_user(user_id: UUID, db: Session = Depends(get_db)):
    user = get_user_or_404(db, user_id)
    db.delete(user)
    db.commit()
    publish_user_event("user.deleted", "USER_DELETED", user_id=user_id)
