import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import urllib.error
import urllib.request
import uuid
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Response, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Credential, UserRole
from app.schemas import CredentialDTO, LoginDTO, RegisterDTO, TokenDTO

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)

JWT_SECRET = os.getenv("JWT_SECRET", "super-secret-key")
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:8000")
TOKEN_EXPIRE_SECONDS = 24 * 3600  # 24 hours


# Password Hashing Helpers

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, hex_hash = stored_hash.split("$", 1)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
        return hmac.compare_digest(dk.hex(), hex_hash)
    except ValueError:
        return False


# JWT Helpers

def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_jwt(user_id: UUID, username: str, role: UserRole) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role.value,
        "exp": int(time.time()) + TOKEN_EXPIRE_SECONDS,
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")
    signature = hmac.new(JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


def decode_jwt(token: str) -> dict:
    try:
        header_b64, payload_b64, sig_b64 = token.split(".")
        signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")
        expected_sig = hmac.new(JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(_b64url_decode(sig_b64), expected_sig):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token signature")
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if payload.get("exp", 0) < int(time.time()):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired")
        return payload
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token format")


def require_admin_token(
    credentials: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
) -> None:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    if decode_jwt(credentials.credentials).get("role") != UserRole.ADMIN.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator privileges required")


# Endpoints

@router.get("/health", summary="Service health check")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"service": "auth-service", "status": "up"}


@router.post(
    "/register",
    response_model=TokenDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account (creates credential + user profile)",
    responses={409: {"description": "Username or email already exists"}},
)
def register(
    dto: RegisterDTO,
    db: Session = Depends(get_db),
    credentials: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
):
    # Only an admin may create admins, except for the very first one
    if dto.role == UserRole.ADMIN:
        stmt = select(Credential.id).where(Credential.role == UserRole.ADMIN).limit(1)
        if db.scalars(stmt).first() is not None:
            require_admin_token(credentials)

    user_id = uuid.uuid4()

    # Stage the credential in auth-db
    cred = Credential(
        id=user_id,
        username=dto.username,
        password_hash=hash_password(dto.password),
        role=dto.role,
    )
    db.add(cred)
    try:
        db.flush() # Check for duplicate username in auth-db before calling user-service
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists",
        )

    # Create the matching user profile in user-service with the same UUID
    user_payload = json.dumps({
        "id": str(user_id),
        "username": dto.username,
        "name": dto.name,
        "email": dto.email,
        "address": dto.address,
        "role": dto.role.value,
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{USER_SERVICE_URL}/api/users",
        data=user_payload,
        headers={"Content-Type": "application/json", 
                 "X-User-Role": "ADMIN"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            if resp.status not in (200, 201):
                raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Failed to create user profile")
    except urllib.error.HTTPError as e:
        db.rollback()
        if e.code == 409:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email already exists")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Error communicating with user-service")
    except (urllib.error.URLError, TimeoutError):
        db.rollback()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="user-service is unreachable")

    # Both succeeded -> commit credential and return JWT
    db.commit()
    token = create_jwt(cred.id, cred.username, cred.role)
    return TokenDTO(access_token=token, user_id=cred.id, username=cred.username, role=cred.role)


@router.post(
    "/login",
    response_model=TokenDTO,
    summary="Authenticate user and return a JWT token",
    responses={401: {"description": "Invalid username or password"}},
)
def login(dto: LoginDTO, db: Session = Depends(get_db)):
    stmt = select(Credential).where(Credential.username == dto.username)
    cred = db.scalars(stmt).first()
    if cred is None or not verify_password(dto.password, cred.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_jwt(cred.id, cred.username, cred.role)
    return TokenDTO(access_token=token, user_id=cred.id, username=cred.username, role=cred.role)


@router.get(
    "/validate",
    summary="Traefik ForwardAuth validation endpoint",
    responses={
        200: {"description": "Token is valid (X-User-Id and X-User-Role headers returned)"},
        401: {"description": "Missing or invalid JWT token"},
    },
)
def validate_token(
    response: Response,
    credentials: HTTPAuthorizationCredentials | None = Security(bearer_scheme),
):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization Bearer header",
        )
    payload = decode_jwt(credentials.credentials)

    response.headers["X-User-Id"] = str(payload["sub"])
    response.headers["X-User-Role"] = str(payload["role"])
    return {"valid": True, "user_id": payload["sub"], "role": payload["role"]}


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a user's credentials",
    dependencies=[Depends(require_admin_token)],
    responses={404: {"description": "Credential not found"}},
)
def delete_credential(user_id: UUID, db: Session = Depends(get_db)):
    cred = db.get(Credential, user_id)
    if cred is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Credential not found")
    db.delete(cred)
    db.commit()
