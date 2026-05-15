from __future__ import annotations
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.utils.config import settings
from src.models.user import User, UserRole

logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer()


def hash_password(password: str) -> str:
    logger.debug("Hashing password")
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    result = pwd_context.verify(plain, hashed)
    logger.debug("Password verification: %s", "match" if result else "mismatch")
    return result


def create_access_token(username: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expire_hours)
    to_encode = {"sub": username, "role": role, "exp": expire}
    token = jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    logger.debug("Created access token for user=%s role=%s", username, role)
    return token


def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
        logger.debug(
            "Decoded token: user=%s role=%s",
            payload.get("sub"),
            payload.get("role"),
        )
        return {"username": payload.get("sub"), "role": payload.get("role")}
    except JWTError:
        logger.warning("Failed to decode token (expired or invalid)")
        return None


async def authenticate_user(
    db: AsyncSession, username: str, password: str
) -> Optional[User]:
    logger.info("Authentication attempt for user=%s", username)
    result = await db.execute(select(User).where(User.username == username))
    user = result.scalar_one_or_none()
    if not user:
        logger.warning("Authentication failed: user=%s not found", username)
        return None
    if not verify_password(password, user.hashed_password):
        logger.warning("Authentication failed: wrong password for user=%s", username)
        return None
    logger.info("Authentication success: user=%s role=%s", username, user.role)
    return user


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    logger.debug("Resolving current user from token")
    data = decode_access_token(credentials.credentials)
    if not data or not data.get("username"):
        logger.warning("Request with invalid/expired token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    result = await db.execute(select(User).where(User.username == data["username"]))
    user = result.scalar_one_or_none()
    if not user:
        logger.warning("Token user=%s not found in database", data.get("username"))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    logger.debug("Authenticated as user=%s role=%s", user.username, user.role)
    return user


async def get_current_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    if current_user.role != UserRole.ADMIN:
        logger.warning(
            "Admin access denied for user=%s role=%s",
            current_user.username,
            current_user.role,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    logger.debug("Admin access granted for user=%s", current_user.username)
    return current_user


async def has_users(db: AsyncSession) -> bool:
    result = await db.execute(select(User))
    user = result.scalars().first()
    logger.debug("has_users: %s", user is not None)
    return user is not None


async def create_first_user(db: AsyncSession) -> User:
    username = settings.admin_username or "admin"
    password = settings.admin_password or "admin"
    logger.info("Creating first admin user: %s", username)
    user = User(
        username=username,
        hashed_password=hash_password(password),
        role=UserRole.ADMIN,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    logger.info("First admin user %s created (id=%s)", user.username, user.id)
    return user
