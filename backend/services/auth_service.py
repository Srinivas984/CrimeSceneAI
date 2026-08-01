import base64
import hashlib
import hmac
import json
import secrets
import re
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlmodel import Session

from backend.config.settings import (
    BOOTSTRAP_ADMIN_PASSWORD,
    BOOTSTRAP_ADMIN_USERNAME,
    JWT_ACCESS_TOKEN_MINUTES,
    JWT_REFRESH_TOKEN_DAYS,
    JWT_SECRET_KEY,
)
from backend.models.user import User
from backend.repositories.user_repository import UserRepository


ROLES = {"ADMIN", "INVESTIGATOR", "VIEWER"}


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000)
    return f"pbkdf2_sha256$310000${_b64encode(salt)}${_b64encode(digest)}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, iterations, salt, digest = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        calculated = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), _b64decode(salt), int(iterations))
        return hmac.compare_digest(calculated, _b64decode(digest))
    except (TypeError, ValueError):
        return False


def _secret() -> bytes:
    if not JWT_SECRET_KEY:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="JWT authentication is not configured")
    return JWT_SECRET_KEY.encode("utf-8")


def create_token(user: User, token_type: str, expires_delta: timedelta) -> str:
    now = datetime.now(UTC)
    payload = {"sub": user.id, "username": user.username, "role": user.role, "type": token_type, "iat": int(now.timestamp()), "exp": int((now + expires_delta).timestamp())}
    header = {"alg": "HS256", "typ": "JWT"}
    signing_input = f"{_b64encode(json.dumps(header, separators=(',', ':')).encode())}.{_b64encode(json.dumps(payload, separators=(',', ':')).encode())}"
    signature = hmac.new(_secret(), signing_input.encode("ascii"), hashlib.sha256).digest()
    return f"{signing_input}.{_b64encode(signature)}"


def decode_token(token: str, expected_type: str) -> dict[str, object]:
    try:
        header, payload, signature = token.split(".")
        signed = f"{header}.{payload}".encode("ascii")
        expected = hmac.new(_secret(), signed, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64decode(signature)):
            raise ValueError("signature")
        decoded = json.loads(_b64decode(payload))
        if decoded.get("type") != expected_type or int(decoded["exp"]) <= int(datetime.now(UTC).timestamp()):
            raise ValueError("expired")
        return decoded
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired authentication token") from None


class AuthService:
    @staticmethod
    def register(session: Session, username: str, password: str, role: str = "INVESTIGATOR") -> User:
        normalized_username = username.strip().lower()
        if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,63}", normalized_username):
            raise ValueError("Username must be 3-64 characters using lowercase letters, numbers, dots, hyphens, or underscores")
        if len(password) < 8:
            raise ValueError("Password must contain at least 8 characters")
        if role not in {"INVESTIGATOR", "VIEWER"}:
            raise ValueError("Public registration cannot assign an administrator role")
        if UserRepository.get_by_username(session, normalized_username):
            raise ValueError("Username is already registered")
        user = User(username=normalized_username, password_hash=hash_password(password), role=role)
        UserRepository.add(session, user); session.commit(); session.refresh(user)
        return user

    @staticmethod
    def ensure_bootstrap_admin(session: Session) -> None:
        if not BOOTSTRAP_ADMIN_PASSWORD or UserRepository.get_by_username(session, BOOTSTRAP_ADMIN_USERNAME):
            return
        UserRepository.add(session, User(username=BOOTSTRAP_ADMIN_USERNAME, password_hash=hash_password(BOOTSTRAP_ADMIN_PASSWORD), role="ADMIN"))
        session.commit()

    @staticmethod
    def authenticate(session: Session, username: str, password: str) -> User | None:
        AuthService.ensure_bootstrap_admin(session)
        user = UserRepository.get_by_username(session, username)
        if user is None or not user.is_active or not verify_password(password, user.password_hash):
            return None
        return user

    @staticmethod
    def tokens_for(user: User) -> dict[str, object]:
        return {"access_token": create_token(user, "access", timedelta(minutes=JWT_ACCESS_TOKEN_MINUTES)), "refresh_token": create_token(user, "refresh", timedelta(days=JWT_REFRESH_TOKEN_DAYS)), "token_type": "bearer", "expires_in": JWT_ACCESS_TOKEN_MINUTES * 60, "user": {"id": user.id, "username": user.username, "role": user.role}}
