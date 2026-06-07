from datetime import datetime

from pydantic import BaseModel, Field

from app.models.upload_job import UploadStatus


class UploadResponse(BaseModel):
    job_id: str
    filename: str
    status: UploadStatus
    message: str


class UploadJobResponse(BaseModel):
    job_id: str
    filename: str
    status: UploadStatus
    total_rows: int = 0
    processed_rows: int = 0
    failed_rows: int = 0
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
