from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.db import get_db
from app.core.redis import get_redis
from app.core.storage import ObjectStorageClient, get_object_storage_client
from app.services.profile.account_deletion import AccountDeletionService
from app.services.profile.auth import InvalidTokenError, TokenType, decode_token
from app.services.profile.models import User
from app.services.profile.service import ProfileService

_bearer_scheme = HTTPBearer()


def get_profile_service(
    db: Annotated[AsyncSession, Depends(get_db)],
    redis: Annotated[Redis, Depends(get_redis)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProfileService:
    return ProfileService(db, redis, settings)


def get_account_deletion_service(
    db: Annotated[AsyncSession, Depends(get_db)],
    storage: Annotated[ObjectStorageClient, Depends(get_object_storage_client)],
) -> AccountDeletionService:
    return AccountDeletionService(db, storage)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
    profile_service: Annotated[ProfileService, Depends(get_profile_service)],
) -> User:
    try:
        user_id = decode_token(credentials.credentials, TokenType.ACCESS, settings)
    except InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token") from exc

    user = await profile_service.get_user(user_id)
    # `deleted_at` closes the stateless-JWT gap: without this check, an
    # access/refresh token issued before deletion would keep
    # authenticating as the tombstoned account until it naturally
    # expires (up to `refresh_token_expire_days`), not immediately.
    if user is None or user.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user
