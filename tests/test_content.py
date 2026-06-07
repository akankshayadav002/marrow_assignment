import asyncio

import pytest
from httpx import AsyncClient

from app.models.upload_job import UploadStatus
from app.services.upload_service import UploadService


async def _wait_for_job_completion(upload_service: UploadService, job_id: str) -> None:
    for _ in range(50):
        job = await upload_service.get_upload_job(job_id)
        if job["status"] in {UploadStatus.COMPLETED.value, UploadStatus.FAILED.value}:
            return
        await asyncio.sleep(0.1)

    raise TimeoutError("Upload job did not complete in time")


@pytest.mark.asyncio
async def test_list_content_pagination(
    client: AsyncClient,
    sample_csv_path,
    db,
) -> None:
    upload_service = UploadService(db)

    with sample_csv_path.open("rb") as csv_file:
        from starlette.datastructures import UploadFile

        upload_file = UploadFile(filename="sample_movies.csv", file=csv_file)
        job = await upload_service.create_upload_job(upload_file)

    await upload_service.process_upload_job(job["_id"])

    response = await client.get("/api/v1/content", params={"page": 1, "page_size": 5})
    assert response.status_code == 200

    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 5
    assert data["total"] >= 5
    assert len(data["items"]) == 5


@pytest.mark.asyncio
async def test_filter_by_release_year(
    client: AsyncClient,
    sample_csv_path,
    db,
) -> None:
    upload_service = UploadService(db)

    with sample_csv_path.open("rb") as csv_file:
        from starlette.datastructures import UploadFile

        upload_file = UploadFile(filename="sample_movies.csv", file=csv_file)
        job = await upload_service.create_upload_job(upload_file)

    await upload_service.process_upload_job(job["_id"])

    response = await client.get("/api/v1/content", params={"release_year": 1995})
    assert response.status_code == 200

    data = response.json()
    assert data["total"] > 0
    for item in data["items"]:
        assert item["release_year"] == 1995


@pytest.mark.asyncio
async def test_filter_by_language(
    client: AsyncClient,
    sample_csv_path,
    db,
) -> None:
    upload_service = UploadService(db)

    with sample_csv_path.open("rb") as csv_file:
        from starlette.datastructures import UploadFile

        upload_file = UploadFile(filename="sample_movies.csv", file=csv_file)
        job = await upload_service.create_upload_job(upload_file)

    await upload_service.process_upload_job(job["_id"])

    response = await client.get("/api/v1/content", params={"language": "en"})
    assert response.status_code == 200
    assert response.json()["total"] > 0


@pytest.mark.asyncio
async def test_sort_by_ratings_desc(
    client: AsyncClient,
    sample_csv_path,
    db,
) -> None:
    upload_service = UploadService(db)

    with sample_csv_path.open("rb") as csv_file:
        from starlette.datastructures import UploadFile

        upload_file = UploadFile(filename="sample_movies.csv", file=csv_file)
        job = await upload_service.create_upload_job(upload_file)

    await upload_service.process_upload_job(job["_id"])

    response = await client.get(
        "/api/v1/content",
        params={"sort_by": "ratings", "sort_order": "desc", "page_size": 10},
    )
    assert response.status_code == 200

    ratings = [
        item["vote_average"]
        for item in response.json()["items"]
        if item["vote_average"] is not None
    ]
    assert ratings == sorted(ratings, reverse=True)


@pytest.mark.asyncio
async def test_sort_by_release_date_asc(
    client: AsyncClient,
    sample_csv_path,
    db,
) -> None:
    upload_service = UploadService(db)

    with sample_csv_path.open("rb") as csv_file:
        from starlette.datastructures import UploadFile

        upload_file = UploadFile(filename="sample_movies.csv", file=csv_file)
        job = await upload_service.create_upload_job(upload_file)

    await upload_service.process_upload_job(job["_id"])

    response = await client.get(
        "/api/v1/content",
        params={"sort_by": "release_date", "sort_order": "asc", "page_size": 10},
    )
    assert response.status_code == 200

    dates = [
        item["release_date"]
        for item in response.json()["items"]
        if item["release_date"] is not None
    ]
    assert dates == sorted(dates)
