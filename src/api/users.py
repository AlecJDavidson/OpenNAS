import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.models.user import User, UserCreate, UserRead, UserUpdate
from src.services.auth_service import (
    get_current_admin,
    hash_password,
)

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(get_current_admin)])


@router.get("/", response_model=list[UserRead])
async def list_users(db: AsyncSession = Depends(get_db)):
    logger.debug("Listing all users")
    result = await db.execute(select(User).order_by(User.id))
    users = list(result.scalars().all())
    logger.debug("Returning %d users", len(users))
    return users


@router.get("/{user_id}", response_model=UserRead)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
    logger.debug("Fetching user id=%s", user_id)
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        logger.warning("User id=%s not found", user_id)
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/", response_model=UserRead, status_code=201)
async def create_user(data: UserCreate, db: AsyncSession = Depends(get_db)):
    logger.info("Creating user: username=%s role=%s", data.username, data.role)
    existing = await db.execute(select(User).where(User.username == data.username))
    if existing.scalar_one_or_none():
        logger.warning("Create user failed: username %s already exists", data.username)
        raise HTTPException(status_code=409, detail="Username already exists")
    user = User(
        username=data.username,
        hashed_password=hash_password(data.password),
        role=data.role,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    logger.info("User %s created (id=%s role=%s)", user.username, user.id, user.role)
    return user


@router.patch("/{user_id}", response_model=UserRead)
async def update_user(
    user_id: int, data: UserUpdate, db: AsyncSession = Depends(get_db)
):
    logger.info("Updating user id=%s", user_id)
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        logger.warning("Update failed: user id=%s not found", user_id)
        raise HTTPException(status_code=404, detail="User not found")
    if data.password is not None:
        logger.debug("User %s: password changed", user_id)
        user.hashed_password = hash_password(data.password)
    if data.role is not None:
        logger.info("User %s: role %s -> %s", user_id, user.role, data.role)
        user.role = data.role
    await db.commit()
    await db.refresh(user)
    logger.info("User %s (id=%s) updated", user.username, user_id)
    return user


@router.delete("/{user_id}", status_code=204)
async def delete_user(user_id: int, db: AsyncSession = Depends(get_db)):
    logger.info("Deleting user id=%s", user_id)
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        logger.warning("Delete failed: user id=%s not found", user_id)
        raise HTTPException(status_code=404, detail="User not found")
    await db.delete(user)
    await db.commit()
    logger.info("User %s (id=%s) deleted", user.username, user_id)
