import logging

from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile

from app.api.deps import get_upload_service
from app.models.upload_job import UploadStatus
from app.schemas.upload import UploadJobResponse, UploadResponse
from app.services.upload_service import UploadService

logger = logging.getLogger(__name__)
router = APIRouter()


async def _process_job_in_background(upload_service: UploadService, job_id: str) -> None:
    try:
        await upload_service.process_upload_job(job_id)
    except Exception:
        logger.exception("Background processing failed for job %s", job_id)


@router.post("", response_model=UploadResponse, status_code=202)
async def upload_csv(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Movie/show data CSV file (up to 1 GB)"),
    upload_service: UploadService = Depends(get_upload_service),
) -> UploadResponse:
    """
    Upload a CSV file containing movie/show data.

    The file is streamed to disk and processed asynchronously in the background
    to support files up to 1 GB without exhausting memory.
    """
    job = await upload_service.create_upload_job(file)
    job_id = job["_id"]

    background_tasks.add_task(_process_job_in_background, upload_service, job_id)

    return UploadResponse(
        job_id=job_id,
        filename=job["filename"],
        status=UploadStatus.PENDING,
        message="Upload accepted. Processing has started in the background.",
    )


@router.get("/{job_id}", response_model=UploadJobResponse)
async def get_upload_status(
    job_id: str,
    upload_service: UploadService = Depends(get_upload_service),
) -> UploadJobResponse:
    """Get the processing status of a CSV upload job."""
    job = await upload_service.get_upload_job(job_id)
    return UploadJobResponse(
        job_id=job["_id"],
        filename=job["filename"],
        status=UploadStatus(job["status"]),
        total_rows=job.get("total_rows", 0),
        processed_rows=job.get("processed_rows", 0),
        failed_rows=job.get("failed_rows", 0),
        error_message=job.get("error_message"),
        created_at=job["created_at"],
        updated_at=job["updated_at"],
    )
