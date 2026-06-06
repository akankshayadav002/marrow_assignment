from fastapi import APIRouter

from app.api.v1 import content, upload

api_router = APIRouter()
api_router.include_router(upload.router, prefix="/uploads", tags=["Uploads"])
api_router.include_router(content.router, prefix="/content", tags=["Content"])
