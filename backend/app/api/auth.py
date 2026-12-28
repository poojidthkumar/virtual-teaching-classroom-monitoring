import time

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import AUTH_RESPONSES, bearer_scheme, get_current_user
from app.core.login_limit import login_limit
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenOut
from app.schemas.user import UserCreate, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Used when the email is unknown, so that response time does not reveal
# whether an account exists.
_DUMMY_HASH = hash_password("not-a-real-password")


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    if not get_settings().registration_open:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "New accounts are created by the admin")
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email is already registered",
        )
    user = User(
        name=payload.name,
        email=email,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenOut)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower()
    address = request.client.host if request.client else ""
    wait = login_limit.wait_seconds(email, address)
    if wait:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed logins. Try again in {-(-wait // 60)} minutes",
            headers={"Retry-After": str(wait)},
        )
    user = db.scalar(select(User).where(User.email == email))
    password_ok = verify_password(
        payload.password, user.password_hash if user else _DUMMY_HASH
    )
    if user is None or not password_ok:
        login_limit.failed(email, address)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is disabled",
        )
    login_limit.succeeded(email)
    settings = get_settings()
    return TokenOut(
        access_token=create_access_token(user.id, user.role),
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
    )


MAX_SESSION_HOURS = 12           # then the password is asked again


@router.post("/renew", response_model=TokenOut, responses={**AUTH_RESPONSES, 403: {"description": "The login is too old"}})
def renew(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme), current_user: User = Depends(get_current_user)):
    """A new token before the old one ends, so a class is not cut off."""
    payload = decode_access_token(credentials.credentials)
    since = int(payload.get("since", payload["iat"]))
    if time.time() - since > MAX_SESSION_HOURS * 3600:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You are signed in for a long time. Please save your work and log in again")
    return TokenOut(access_token=create_access_token(current_user.id, current_user.role, since=since),
                    expires_in=get_settings().access_token_expire_minutes * 60, user=UserOut.model_validate(current_user))


@router.get("/me", response_model=UserOut)
def read_current_user(current_user: User = Depends(get_current_user)):
    return current_user
