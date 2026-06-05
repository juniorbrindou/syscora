import os
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from config import TRUST_PROXY_HEADERS
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status, Cookie, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from typing import Optional

import models
from database import get_db

load_dotenv()

ENV = os.getenv("ENV", "development").lower()
SECRET_KEY = os.getenv("SECRET_KEY")
_TRUST_PROXY_HEADERS = TRUST_PROXY_HEADERS

if ENV == "production":
    if not SECRET_KEY or SECRET_KEY == "syscora-super-secret-key-change-this-in-production-2024":
        raise RuntimeError(
            "CRITICAL SECURITY ERROR: SECRET_KEY must be set in production to a secure random value. "
            "Using the default hardcoded key is strictly prohibited."
        )
else:
    if not SECRET_KEY:
        SECRET_KEY = "syscora-super-secret-key-change-this-in-production-2024"

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
http_bearer = HTTPBearer(auto_error=False)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": str(user_id), "exp": expire, "type": "access"}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {"sub": str(user_id), "exp": expire, "type": "refresh"}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer),
    access_token: Optional[str] = Cookie(None),
    db: Session = Depends(get_db),
) -> models.User:
    token = None
    if credentials:
        token = credentials.credentials
    elif access_token:
        token = access_token

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token invalide ou expiré",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not token:
        raise credentials_exception

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        # Prevent token type confusion: refresh tokens cannot be used as access tokens
        if payload.get("type") == "refresh":
            raise credentials_exception

        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (JWTError, ValueError):
        raise credentials_exception

    # Check if token is blacklisted
    is_blacklisted = db.query(models.BlacklistedToken).filter(
        models.BlacklistedToken.token == token
    ).first()
    if is_blacklisted:
        raise credentials_exception

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None or not user.is_active:
        raise credentials_exception
    return user


def require_admin(current_user: models.User = Depends(get_current_user)) -> models.User:
    if current_user.role != models.RoleEnum.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès administrateur requis")
    return current_user


class RoleChecker:
    """FastAPI dependency to verify if current user has one of the allowed roles."""
    def __init__(self, *allowed_roles: models.RoleEnum):
        self.allowed_roles = allowed_roles

    def __call__(self, current_user: models.User = Depends(get_current_user)) -> models.User:
        if current_user.role not in self.allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Vous n'avez pas les autorisations nécessaires pour effectuer cette action."
            )
        return current_user


def blacklist_token(token: str, db: Session) -> None:
    """Decodes the JWT to find its expiration, and records it in database."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        exp = payload.get("exp")
        if exp:
            expires_at = datetime.fromtimestamp(exp, tz=timezone.utc)
        else:
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    except JWTError:
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    # Check if already blacklisted
    exists = db.query(models.BlacklistedToken).filter(models.BlacklistedToken.token == token).first()
    if not exists:
        db_token = models.BlacklistedToken(token=token, expires_at=expires_at)
        db.add(db_token)
        db.commit()


class InMemoryRateLimiter:
    def __init__(self, requests_limit: int, window_seconds: int, detail: str = "Trop de tentatives. Veuillez réessayer plus tard."):
        self.requests_limit = requests_limit
        self.window_seconds = window_seconds
        self.detail = detail
        # Maps IP to list of request timestamps
        self.history: dict[str, list[float]] = defaultdict(list)

    def check(self, ip: str) -> None:
        now = time.time()
        # Keep only timestamps that fall within the sliding window
        self.history[ip] = [t for t in self.history[ip] if now - t < self.window_seconds]

        if len(self.history[ip]) >= self.requests_limit:
            oldest = self.history[ip][0]
            retry_after = int(self.window_seconds - (now - oldest))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=self.detail,
                headers={"Retry-After": str(retry_after)}
            )

        self.history[ip].append(now)


login_rate_limiter = InMemoryRateLimiter(
    requests_limit=5,
    window_seconds=60,
    detail="Trop de tentatives de connexion. Veuillez réessayer plus tard.",
)
resend_verification_rate_limiter = InMemoryRateLimiter(
    requests_limit=3,
    window_seconds=300,
    detail="Trop de demandes de renvoi. Veuillez réessayer dans quelques minutes.",
)
forgot_password_rate_limiter = InMemoryRateLimiter(
    requests_limit=3,
    window_seconds=300,
    detail="Trop de demandes de réinitialisation. Veuillez réessayer dans quelques minutes.",
)
token_auth_rate_limiter = InMemoryRateLimiter(
    requests_limit=5,
    window_seconds=60,
    detail="Trop de tentatives. Veuillez réessayer plus tard.",
)
refresh_rate_limiter = InMemoryRateLimiter(
    requests_limit=10,
    window_seconds=60,
    detail="Trop de demandes de rafraîchissement. Veuillez réessayer plus tard.",
)


def _get_client_ip(request: Request) -> str:
    """Retourne l'IP client : X-Forwarded-For uniquement si TRUST_PROXY_HEADERS=true."""
    if _TRUST_PROXY_HEADERS:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit_login(request: Request) -> None:
    login_rate_limiter.check(_get_client_ip(request))


def rate_limit_resend_verification(request: Request) -> None:
    resend_verification_rate_limiter.check(_get_client_ip(request))


def rate_limit_forgot_password(request: Request) -> None:
    forgot_password_rate_limiter.check(_get_client_ip(request))


def rate_limit_token_auth(request: Request) -> None:
    token_auth_rate_limiter.check(_get_client_ip(request))


def rate_limit_refresh(request: Request) -> None:
    refresh_rate_limiter.check(_get_client_ip(request))


