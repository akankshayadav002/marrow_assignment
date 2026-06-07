import ast
import csv
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from app.core.exceptions import ValidationError
from app.models.content import ContentDocument

REQUIRED_COLUMNS = {
    "budget",
    "homepage",
    "original_language",
    "original_title",
    "overview",
    "release_date",
    "revenue",
    "runtime",
    "status",
    "title",
    "vote_average",
    "vote_count",
    "production_company_id",
    "genre_id",
    "languages",
}


def _parse_optional_float(value: str) -> float | None:
    value = value.strip()
    if not value:
        return None
    return float(value)


def _parse_optional_int(value: str) -> int | None:
    value = value.strip()
    if not value:
        return None
    return int(float(value))


def _parse_languages(value: str) -> list[str]:
    value = value.strip()
    if not value:
        return []

    try:
        parsed = ast.literal_eval(value)
    except (SyntaxError, ValueError) as exc:
        raise ValidationError(f"Invalid languages format: {value}") from exc

    if not isinstance(parsed, list):
        raise ValidationError(f"Languages must be a list: {value}")

    return [str(item) for item in parsed]


def _parse_release_date(value: str) -> tuple[datetime | None, int | None]:
    value = value.strip()
    if not value:
        return None, None

    try:
        parsed = datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ValidationError(f"Invalid release_date format: {value}") from exc

    return parsed, parsed.year


def parse_row(row: dict[str, str], upload_job_id: str) -> dict[str, Any]:
    release_date, release_year = _parse_release_date(row.get("release_date", ""))

    return ContentDocument.to_document(
        upload_job_id=upload_job_id,
        budget=_parse_optional_float(row.get("budget", "")),
        homepage=row.get("homepage", "").strip() or None,
        original_language=row.get("original_language", "").strip() or None,
        original_title=row.get("original_title", "").strip() or None,
        overview=row.get("overview", "").strip() or None,
        release_date=release_date,
        release_year=release_year,
        revenue=_parse_optional_float(row.get("revenue", "")),
        runtime=_parse_optional_int(row.get("runtime", "")),
        status=row.get("status", "").strip() or None,
        title=row.get("title", "").strip() or None,
        vote_average=_parse_optional_float(row.get("vote_average", "")),
        vote_count=_parse_optional_float(row.get("vote_count", "")),
        production_company_id=_parse_optional_int(row.get("production_company_id", "")),
        genre_id=_parse_optional_int(row.get("genre_id", "")),
        languages=_parse_languages(row.get("languages", "")),
    )


def validate_csv_headers(fieldnames: list[str] | None) -> None:
    if not fieldnames:
        raise ValidationError("CSV file is empty or missing a header row")

    missing = REQUIRED_COLUMNS - set(fieldnames)
    if missing:
        raise ValidationError(f"CSV is missing required columns: {', '.join(sorted(missing))}")


def iter_csv_rows(file_path: Path) -> Iterator[tuple[int, dict[str, str]]]:
    with file_path.open("r", encoding="utf-8", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        validate_csv_headers(reader.fieldnames)

        for row_number, row in enumerate(reader, start=2):
            yield row_number, row
