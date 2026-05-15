import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.models.user import UserCreate, TokenResponse, UserRead
from src.services.auth_service import (
    authenticate_user,
    create_access_token,
    get_current_user,
    has_users,
    hash_password,
    User,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/setup", response_model=UserRead)
async def setup_first_user(data: UserCreate, db: AsyncSession = Depends(get_db)):
    if await has_users(db):
        logger.warning("Setup attempted but users already exist")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user already exists. Setup is disabled.",
        )
    from src.models.user import UserRole

    logger.info("Setting up first user: %s", data.username)
    user = User(
        username=data.username,
        hashed_password=hash_password(data.password),
        role=UserRole.ADMIN,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    logger.info("First user %s created (id=%s)", user.username, user.id)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(data: UserCreate, db: AsyncSession = Depends(get_db)):
    logger.info("Login attempt: user=%s", data.username)
    user = await authenticate_user(db, data.username, data.password)
    if not user:
        logger.warning("Failed login attempt: user=%s", data.username)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_access_token(user.username, user.role)
    logger.info("Login success: user=%s role=%s", user.username, user.role)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserRead)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    logger.debug("User %s checked /me", current_user.username)
    return current_user
