from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.db.indexes import ensure_indexes
from app.db.mongodb import close_mongo_connection, get_database, init_mongo
from app.main import app

TEST_DB_NAME = "imdb_content_test"
SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"


@pytest.fixture(autouse=True)
def configure_test_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "mongodb_db_name", TEST_DB_NAME)
    monkeypatch.setattr(settings, "upload_dir", Path("./test_uploads"))
    settings.upload_dir.mkdir(parents=True, exist_ok=True)


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    await init_mongo()
    db = get_database()
    await ensure_indexes(db)

    for collection_name in ["contents", "upload_jobs"]:
        await db[collection_name].delete_many({})

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client

    for collection_name in ["contents", "upload_jobs"]:
        await db[collection_name].delete_many({})

    for file in settings.upload_dir.glob("*.csv"):
        file.unlink(missing_ok=True)

    await close_mongo_connection()


@pytest_asyncio.fixture
async def db(client: AsyncClient) -> AsyncGenerator:
    yield get_database()


@pytest.fixture
def sample_csv_path() -> Path:
    return SAMPLES_DIR / "sample_movies.csv"
