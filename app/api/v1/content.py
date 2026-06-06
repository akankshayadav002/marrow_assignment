from fastapi import APIRouter, Depends, Query

from app.api.deps import get_content_service
from app.schemas.common import PaginatedResponse
from app.schemas.content import ContentItem, ContentListParams, SortField, SortOrder
from app.services.content_service import ContentService

router = APIRouter()


@router.get("", response_model=PaginatedResponse[ContentItem])
async def list_content(
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    release_year: int | None = Query(
        default=None,
        ge=1800,
        le=2100,
        description="Filter by year of release",
    ),
    language: str | None = Query(
        default=None,
        min_length=1,
        max_length=50,
        description="Filter by language (matches original_language or languages list)",
    ),
    sort_by: SortField = Query(
        default=SortField.RELEASE_DATE,
        description="Field to sort by: release_date or ratings",
    ),
    sort_order: SortOrder = Query(
        default=SortOrder.DESC,
        description="Sort direction: asc or desc",
    ),
    content_service: ContentService = Depends(get_content_service),
) -> PaginatedResponse[ContentItem]:
    """
    List all movies/shows with pagination, filtering, and sorting.

    **Filtering:** `release_year`, `language`

    **Sorting:** `release_date` or `ratings` (vote_average), ascending or descending
    """
    params = ContentListParams(
        page=page,
        page_size=page_size,
        release_year=release_year,
        language=language,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return await content_service.list_content(params)
