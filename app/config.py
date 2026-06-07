from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    app_name: str = "IMDb Content Upload & Review API"
    app_version: str = "1.0.0"
    debug: bool = False

    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "imdb_content"

    upload_dir: Path = Path("./uploads")
    csv_batch_size: int = 1000
    max_upload_size_bytes: int = 1_073_741_824  # 1 GB

    default_page_size: int = 20
    max_page_size: int = 100


settings = Settings()
