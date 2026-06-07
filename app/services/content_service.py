import math

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models.content import ContentDocument
from app.schemas.common import PaginatedResponse
from app.schemas.content import ContentItem, ContentListParams, SortField, SortOrder


class ContentService:
    def __init__(self, db: AsyncIOMotorDatabase) -> None:
        self._collection = db[ContentDocument.COLLECTION]

    async def list_content(self, params: ContentListParams) -> PaginatedResponse[ContentItem]:
        query = self._build_filter(params)
        sort_field, sort_direction = self._build_sort(params)

        total = await self._collection.count_documents(query)
        skip = (params.page - 1) * params.page_size

        cursor = (
            self._collection.find(query)
            .sort(sort_field, sort_direction)
            .skip(skip)
            .limit(params.page_size)
        )

        items = [self._to_schema(doc) async for doc in cursor]
        total_pages = math.ceil(total / params.page_size) if total else 0

        return PaginatedResponse(
            items=items,
            total=total,
            page=params.page,
            page_size=params.page_size,
            total_pages=total_pages,
        )

    def _build_filter(self, params: ContentListParams) -> dict:
        query: dict = {}

        if params.release_year is not None:
            query["release_year"] = params.release_year

        if params.language is not None:
            language = params.language.strip().lower()
            query["$or"] = [
                {"original_language": {"$regex": f"^{language}$", "$options": "i"}},
                {"languages": {"$regex": language, "$options": "i"}},
            ]

        return query

    def _build_sort(self, params: ContentListParams) -> tuple[str, int]:
        direction = 1 if params.sort_order == SortOrder.ASC else -1

        if params.sort_by == SortField.RATINGS:
            return "vote_average", direction

        return "release_date", direction

    @staticmethod
    def _to_schema(document: dict) -> ContentItem:
        return ContentItem(
            id=str(document["_id"]),
            title=document.get("title"),
            original_title=document.get("original_title"),
            overview=document.get("overview"),
            release_date=document.get("release_date"),
            release_year=document.get("release_year"),
            original_language=document.get("original_language"),
            languages=document.get("languages", []),
            vote_average=document.get("vote_average"),
            vote_count=document.get("vote_count"),
            runtime=document.get("runtime"),
            budget=document.get("budget"),
            revenue=document.get("revenue"),
            status=document.get("status"),
            genre_id=document.get("genre_id"),
            production_company_id=document.get("production_company_id"),
            homepage=document.get("homepage"),
        )
