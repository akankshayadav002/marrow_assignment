import pytest
from httpx import AsyncClient

from app.models.upload_job import UploadStatus


@pytest.mark.asyncio
async def test_upload_csv_returns_job(client: AsyncClient, sample_csv_path) -> None:
    with sample_csv_path.open("rb") as csv_file:
        response = await client.post(
            "/api/v1/uploads",
            files={"file": ("sample_movies.csv", csv_file, "text/csv")},
        )

    assert response.status_code == 202
    data = response.json()
    assert data["status"] == UploadStatus.PENDING
    assert "job_id" in data


@pytest.mark.asyncio
async def test_upload_rejects_non_csv(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/uploads",
        files={"file": ("data.txt", b"not a csv", "text/plain")},
    )

    assert response.status_code == 422
    assert "CSV" in response.json()["detail"]


@pytest.mark.asyncio
async def test_upload_job_status_lifecycle(
    client: AsyncClient,
    sample_csv_path,
) -> None:
    with sample_csv_path.open("rb") as csv_file:
        upload_response = await client.post(
            "/api/v1/uploads",
            files={"file": ("sample_movies.csv", csv_file, "text/csv")},
        )

    job_id = upload_response.json()["job_id"]

    status_response = await client.get(f"/api/v1/uploads/{job_id}")
    assert status_response.status_code == 200

    status_data = status_response.json()
    assert status_data["job_id"] == job_id
    assert status_data["status"] in {
        UploadStatus.PENDING,
        UploadStatus.PROCESSING,
        UploadStatus.COMPLETED,
    }


@pytest.mark.asyncio
async def test_get_nonexistent_job_returns_404(client: AsyncClient) -> None:
    response = await client.get("/api/v1/uploads/nonexistent-id")
    assert response.status_code == 404
