import logging
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import UploadFile
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.config import settings
from app.core.exceptions import NotFoundError, ValidationError
from app.models.upload_job import UploadJobDocument, UploadStatus
from app.services.csv_parser import iter_csv_rows, parse_row

logger = logging.getLogger(__name__)


class UploadService:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self._db = db
        self._jobs = db[UploadJobDocument.COLLECTION]
        self._contents = db["contents"]

    async def create_upload_job(self, file: UploadFile) -> dict:
        if not file.filename or not file.filename.lower().endswith(".csv"):
            raise ValidationError("Only CSV files are supported")

        job_id = str(uuid.uuid4())
        settings.upload_dir.mkdir(parents=True, exist_ok=True)
        file_path = settings.upload_dir / f"{job_id}.csv"

        total_bytes = await self._stream_file_to_disk(file, file_path)
        if total_bytes == 0:
            file_path.unlink(missing_ok=True)
            raise ValidationError("Uploaded file is empty")

        job = UploadJobDocument.to_document(
            job_id=job_id,
            filename=file.filename,
            file_path=str(file_path),
            status=UploadStatus.PENDING,
        )
        await self._jobs.insert_one(job)
        return job

    async def process_upload_job(self, job_id: str) -> None:
        job = await self._jobs.find_one({"_id": job_id})
        if job is None:
            raise NotFoundError(f"Upload job {job_id} not found")

        await self._update_job(
            job_id,
            status=UploadStatus.PROCESSING,
            error_message=None,
        )

        file_path = Path(job["file_path"])
        batch: list[dict] = []
        processed_rows = 0
        failed_rows = 0

        try:
            for row_number, row in iter_csv_rows(file_path):
                try:
                    batch.append(parse_row(row, job_id))
                except ValidationError as exc:
                    failed_rows += 1
                    logger.warning("Row %s skipped: %s", row_number, exc.message)
                    continue

                if len(batch) >= settings.csv_batch_size:
                    await self._contents.insert_many(batch)
                    processed_rows += len(batch)
                    batch.clear()
                    await self._update_job(
                        job_id,
                        processed_rows=processed_rows,
                        failed_rows=failed_rows,
                    )

            if batch:
                await self._contents.insert_many(batch)
                processed_rows += len(batch)

            await self._update_job(
                job_id,
                status=UploadStatus.COMPLETED,
                total_rows=processed_rows + failed_rows,
                processed_rows=processed_rows,
                failed_rows=failed_rows,
            )
        except Exception as exc:
            logger.exception("Upload job %s failed", job_id)
            await self._update_job(
                job_id,
                status=UploadStatus.FAILED,
                processed_rows=processed_rows,
                failed_rows=failed_rows,
                error_message=str(exc),
            )
            raise

    async def get_upload_job(self, job_id: str) -> dict:
        job = await self._jobs.find_one({"_id": job_id})
        if job is None:
            raise NotFoundError(f"Upload job {job_id} not found")
        return job

    async def _stream_file_to_disk(self, file: UploadFile, destination: Path) -> int:
        total_bytes = 0
        chunk_size = 1024 * 1024  # 1 MB chunks for large files

        with destination.open("wb") as output:
            while True:
                chunk = await file.read(chunk_size)
                if not chunk:
                    break

                total_bytes += len(chunk)
                if total_bytes > settings.max_upload_size_bytes:
                    output.close()
                    destination.unlink(missing_ok=True)
                    raise ValidationError(
                        f"File exceeds maximum allowed size of "
                        f"{settings.max_upload_size_bytes} bytes (1 GB)"
                    )

                output.write(chunk)

        return total_bytes

    async def _update_job(self, job_id: str, **fields) -> None:
        fields["updated_at"] = datetime.utcnow()
        if "status" in fields and isinstance(fields["status"], UploadStatus):
            fields["status"] = fields["status"].value

        await self._jobs.update_one({"_id": job_id}, {"$set": fields})
