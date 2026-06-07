from datetime import datetime
from enum import StrEnum
from typing import Any


class UploadStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class UploadJobDocument:
    COLLECTION = "upload_jobs"

    @staticmethod
    def to_document(
        *,
        job_id: str,
        filename: str,
        file_path: str,
        status: UploadStatus = UploadStatus.PENDING,
        total_rows: int = 0,
        processed_rows: int = 0,
        failed_rows: int = 0,
        error_message: str | None = None,
    ) -> dict[str, Any]:
        now = datetime.utcnow()
        return {
            "_id": job_id,
            "filename": filename,
            "file_path": file_path,
            "status": status.value,
            "total_rows": total_rows,
            "processed_rows": processed_rows,
            "failed_rows": failed_rows,
            "error_message": error_message,
            "created_at": now,
            "updated_at": now,
        }
