from collections.abc import AsyncGenerator

from fastapi import Depends
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.db.mongodb import get_database
from app.services.content_service import ContentService
from app.services.upload_service import UploadService


async def get_db() -> AsyncGenerator[AsyncIOMotorDatabase, None]:
    yield get_database()


def get_upload_service(
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> UploadService:
    return UploadService(db)


def get_content_service(
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> ContentService:
    return ContentService(db)
