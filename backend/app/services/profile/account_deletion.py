"""DPDP-compliant self-serve account deletion (PROJECT.md §6.5/§7):
anonymizes PII while keeping row shells intact so `CreditTransaction`'s
FKs into `ReadingRequest`/`OcrRequest`/`PalmAnalysisRequest` stay valid
— the financial ledger is immutable, per PROJECT.md principle 2, so
those rows are never hard-deleted. Uploaded images have no such ledger
dependency and are hard-deleted immediately, ahead of the 14-day
storage lifecycle rule.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import utcnow
from app.core.storage import ObjectStorageClient
from app.services.entitlement.models import OcrRequest, PalmAnalysisRequest, ReadingRequest
from app.services.profile.auth import hash_password
from app.services.profile.models import BirthProfile, User


class AccountDeletionService:
    def __init__(self, db: AsyncSession, storage: ObjectStorageClient):
        self._db = db
        self._storage = storage

    async def delete_account(self, user_id: uuid.UUID) -> None:
        self._storage.delete_by_prefix(f"ocr/{user_id}/")
        self._storage.delete_by_prefix(f"palm/{user_id}/")

        profiles = await self._db.scalars(select(BirthProfile).where(BirthProfile.user_id == user_id))
        for profile in profiles:
            profile.label = None
            profile.birth_date = None
            profile.birth_time = None
            profile.birth_place_text = None
            profile.latitude = None
            profile.longitude = None

        reading_requests = await self._db.scalars(select(ReadingRequest).where(ReadingRequest.user_id == user_id))
        for reading_request in reading_requests:
            reading_request.generated_text = None

        ocr_requests = await self._db.scalars(select(OcrRequest).where(OcrRequest.user_id == user_id))
        for ocr_request in ocr_requests:
            ocr_request.extracted_data = None

        palm_requests = await self._db.scalars(
            select(PalmAnalysisRequest).where(PalmAnalysisRequest.user_id == user_id)
        )
        for palm_request in palm_requests:
            palm_request.extracted_features = None

        user = await self._db.get(User, user_id)
        if user is None:
            return
        # A real (but unguessable) argon2 hash rather than a garbage
        # string — keeps `verify_password`'s well-formed-hash assumption
        # intact instead of risking an unhandled parse error on login.
        user.hashed_password = hash_password(str(uuid.uuid4()))
        user.email = f"deleted-{uuid.uuid4()}@antardrishti.invalid"
        user.deleted_at = utcnow()

        await self._db.commit()
