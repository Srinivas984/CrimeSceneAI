from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from sqlmodel import Session

from backend.database.engine import engine
from backend.models.user import User
from backend.services.auth_service import AuthService, decode_token


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class RefreshRequest(BaseModel):
    refresh_token: str


class RegistrationRequest(LoginRequest):
    role: str = Field(default="INVESTIGATOR", pattern="^(INVESTIGATOR|VIEWER)$")


@router.post("/register", status_code=201)
def register(payload: RegistrationRequest):
    with Session(engine) as session:
        try:
            user = AuthService.register(session, payload.username, payload.password, payload.role)
        except ValueError as error:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error
        return AuthService.tokens_for(user)


@router.post("/login")
def login(payload: LoginRequest):
    with Session(engine) as session:
        user = AuthService.authenticate(session, payload.username, payload.password)
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")
        return AuthService.tokens_for(user)


@router.post("/refresh")
def refresh(payload: RefreshRequest):
    claims = decode_token(payload.refresh_token, "refresh")
    with Session(engine) as session:
        user = session.get(User, str(claims.get("sub", "")))
        if user is None or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
        return AuthService.tokens_for(user)


@router.post("/logout", status_code=204)
def logout():
    # Access tokens are stateless; clients discard both tokens on logout.
    return None
