import base64
import hashlib
import hmac
import json
import os
import time

JWT_SECRET = os.environ["JWT_SECRET"].encode()


def _decode(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def verify_jwt(token: str) -> dict:
    """Returns the claims of a valid HS256 token issued by auth-service."""
    header, payload, signature = token.split(".")
    expected = hmac.new(JWT_SECRET, f"{header}.{payload}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(_decode(signature), expected):
        raise ValueError("Invalid signature")
    claims = json.loads(_decode(payload))
    if claims["exp"] <= time.time():
        raise ValueError("Token expired")
    return claims
