import os
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Optional

from config import TRUST_PROXY_HEADERS
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status, Cookie, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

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


def create_access_token(user_id: int, tenant_slug: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": str(user_id), "tenant": tenant_slug, "exp": expire, "type": "access"}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(user_id: int, tenant_slug: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {"sub": str(user_id), "tenant": tenant_slug, "exp": expire, "type": "refresh"}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


SUPERADMIN_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("SUPERADMIN_ACCESS_TOKEN_EXPIRE_MINUTES", "60"))


def create_superadmin_access_token(email: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=SUPERADMIN_ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": email, "role": "superadmin", "exp": expire, "type": "access"}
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
        if payload.get("type") == "refresh":
            raise credentials_exception
        if payload.get("role") == "superadmin":
            raise credentials_exception

        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (JWTError, ValueError):
        raise credentials_exception

    is_blacklisted = db.query(models.BlacklistedToken).filter(
        models.BlacklistedToken.token == token
    ).first()
    if is_blacklisted:
        raise credentials_exception

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None or not user.is_active:
        raise credentials_exception
    return user


def get_current_tenant_slug(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer),
    access_token: Optional[str] = Cookie(None),
) -> Optional[str]:
    """Dépendance légère : retourne le tenant_slug du JWT sans vérification DB."""
    token = None
    if credentials:
        token = credentials.credentials
    elif access_token:
        token = access_token
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("tenant")
    except JWTError:
        return None


def require_admin(current_user: models.User = Depends(get_current_user)) -> models.User:
    if current_user.role != models.RoleEnum.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès administrateur requis")
    return current_user


class RoleChecker:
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
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        exp = payload.get("exp")
        if exp:
            expires_at = datetime.fromtimestamp(exp, tz=timezone.utc)
        else:
            expires_at = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    except JWTError:
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    exists = db.query(models.BlacklistedToken).filter(models.BlacklistedToken.token == token).first()
    if not exists:
        db_token = models.BlacklistedToken(token=token, expires_at=expires_at)
        db.add(db_token)
        db.commit()


class RedisRateLimiter:
    """Rate limiter Redis (sliding window via ZADD/ZREMRANGEBYSCORE).

    Utilisé en production si REDIS_URL est défini.
    Fallback transparent vers InMemoryRateLimiter si Redis est indisponible.
    """

    def __init__(self, requests_limit: int, window_seconds: int, detail: str, key_prefix: str):
        self.requests_limit = requests_limit
        self.window_seconds = window_seconds
        self.detail = detail
        self.key_prefix = key_prefix
        self._client = None
        self._fallback: "InMemoryRateLimiter | None" = None
        self._init_redis()

    def _init_redis(self) -> None:
        redis_url = os.getenv("REDIS_URL")
        if not redis_url:
            return
        try:
            import redis as _redis
            self._client = _redis.from_url(redis_url, decode_responses=True, socket_connect_timeout=2)
            self._client.ping()
        except Exception:
            self._client = None

    def check(self, ip: str) -> None:
        if self._client is None:
            if self._fallback is None:
                self._fallback = InMemoryRateLimiter(
                    self.requests_limit, self.window_seconds, self.detail
                )
            self._fallback.check(ip)
            return

        key = f"rl:{self.key_prefix}:{ip}"
        now = time.time()
        window_start = now - self.window_seconds

        try:
            pipe = self._client.pipeline()
            pipe.zremrangebyscore(key, "-inf", window_start)
            pipe.zadd(key, {str(now): now})
            pipe.zcard(key)
            pipe.expire(key, self.window_seconds + 1)
            _, _, count, _ = pipe.execute()
        except Exception:
            return

        if count > self.requests_limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=self.detail,
                headers={"Retry-After": str(self.window_seconds)},
            )

    # Compatibilité avec les tests qui appellent .history.clear()
    class _FakeHistory:
        def clear(self): pass

    @property
    def history(self):
        if self._fallback:
            return self._fallback.history
        return self._FakeHistory()


class InMemoryRateLimiter:
    def __init__(self, requests_limit: int, window_seconds: int, detail: str = "Trop de tentatives. Veuillez réessayer plus tard."):
        self.requests_limit = requests_limit
        self.window_seconds = window_seconds
        self.detail = detail
        self.history: dict[str, list[float]] = defaultdict(list)

    def check(self, ip: str) -> None:
        now = time.time()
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


login_rate_limiter = RedisRateLimiter(
    requests_limit=5,
    window_seconds=60,
    detail="Trop de tentatives de connexion. Veuillez réessayer plus tard.",
    key_prefix="login",
)
resend_verification_rate_limiter = RedisRateLimiter(
    requests_limit=3,
    window_seconds=300,
    detail="Trop de demandes de renvoi. Veuillez réessayer dans quelques minutes.",
    key_prefix="resend",
)
forgot_password_rate_limiter = RedisRateLimiter(
    requests_limit=3,
    window_seconds=300,
    detail="Trop de demandes de réinitialisation. Veuillez réessayer dans quelques minutes.",
    key_prefix="forgot",
)
token_auth_rate_limiter = RedisRateLimiter(
    requests_limit=5,
    window_seconds=60,
    detail="Trop de tentatives. Veuillez réessayer plus tard.",
    key_prefix="token_auth",
)
refresh_rate_limiter = RedisRateLimiter(
    requests_limit=10,
    window_seconds=60,
    detail="Trop de demandes de rafraîchissement. Veuillez réessayer plus tard.",
    key_prefix="refresh",
)


def _get_client_ip(request: Request) -> str:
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
