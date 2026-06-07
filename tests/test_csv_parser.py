import pytest

from app.core.exceptions import ValidationError
from app.services.csv_parser import parse_row, validate_csv_headers


def test_validate_csv_headers_success() -> None:
    headers = [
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
    ]
    validate_csv_headers(headers)


def test_validate_csv_headers_missing_columns() -> None:
    with pytest.raises(ValidationError, match="missing required columns"):
        validate_csv_headers(["title", "release_date"])


def test_parse_row_success() -> None:
    row = {
        "budget": "30000000.0",
        "homepage": "http://example.com",
        "original_language": "en",
        "original_title": "Toy Story",
        "overview": "A great movie",
        "release_date": "1995-10-30",
        "revenue": "373554033.0",
        "runtime": "81",
        "status": "Released",
        "title": "Toy Story",
        "vote_average": "7.7",
        "vote_count": "5415.0",
        "production_company_id": "3",
        "genre_id": "16",
        "languages": "['English']",
    }

    document = parse_row(row, "job-123")

    assert document["title"] == "Toy Story"
    assert document["release_year"] == 1995
    assert document["vote_average"] == 7.7
    assert document["languages"] == ["English"]
    assert document["upload_job_id"] == "job-123"


def test_parse_row_invalid_release_date() -> None:
    row = {
        "budget": "",
        "homepage": "",
        "original_language": "en",
        "original_title": "Test",
        "overview": "",
        "release_date": "invalid-date",
        "revenue": "",
        "runtime": "",
        "status": "",
        "title": "Test",
        "vote_average": "",
        "vote_count": "",
        "production_company_id": "",
        "genre_id": "",
        "languages": "['English']",
    }

    with pytest.raises(ValidationError, match="release_date"):
        parse_row(row, "job-123")
