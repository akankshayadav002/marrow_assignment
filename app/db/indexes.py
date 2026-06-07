from motor.motor_asyncio import AsyncIOMotorDatabase


async def ensure_indexes(db: AsyncIOMotorDatabase) -> None:
    contents = db["contents"]
    upload_jobs = db["upload_jobs"]

    await contents.create_index("release_year")
    await contents.create_index("original_language")
    await contents.create_index("languages")
    await contents.create_index("release_date")
    await contents.create_index("vote_average")
    await contents.create_index([("release_date", 1), ("vote_average", -1)])
    await contents.create_index("upload_job_id")

    await upload_jobs.create_index("status")
    await upload_jobs.create_index("created_at")
