from datetime import datetime
from typing import Any


class ContentDocument:
    COLLECTION = "contents"

    @staticmethod
    def to_document(
        *,
        upload_job_id: str,
        budget: float | None,
        homepage: str | None,
        original_language: str | None,
        original_title: str | None,
        overview: str | None,
        release_date: datetime | None,
        release_year: int | None,
        revenue: float | None,
        runtime: int | None,
        status: str | None,
        title: str | None,
        vote_average: float | None,
        vote_count: float | None,
        production_company_id: int | None,
        genre_id: int | None,
        languages: list[str],
    ) -> dict[str, Any]:
        return {
            "upload_job_id": upload_job_id,
            "budget": budget,
            "homepage": homepage,
            "original_language": original_language,
            "original_title": original_title,
            "overview": overview,
            "release_date": release_date,
            "release_year": release_year,
            "revenue": revenue,
            "runtime": runtime,
            "status": status,
            "title": title,
            "vote_average": vote_average,
            "vote_count": vote_count,
            "production_company_id": production_company_id,
            "genre_id": genre_id,
            "languages": languages,
            "created_at": datetime.utcnow(),
        }
