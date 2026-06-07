from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class SortField(StrEnum):
    RELEASE_DATE = "release_date"
    RATINGS = "ratings"


class SortOrder(StrEnum):
    ASC = "asc"
    DESC = "desc"


class ContentListParams(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    release_year: int | None = Field(default=None, ge=1800, le=2100)
    language: str | None = Field(default=None, min_length=1, max_length=50)
    sort_by: SortField = SortField.RELEASE_DATE
    sort_order: SortOrder = SortOrder.DESC


class ContentItem(BaseModel):
    id: str
    title: str | None = None
    original_title: str | None = None
    overview: str | None = None
    release_date: datetime | None = None
    release_year: int | None = None
    original_language: str | None = None
    languages: list[str] = Field(default_factory=list)
    vote_average: float | None = None
    vote_count: float | None = None
    runtime: int | None = None
    budget: float | None = None
    revenue: float | None = None
    status: str | None = None
    genre_id: int | None = None
    production_company_id: int | None = None
    homepage: str | None = None
