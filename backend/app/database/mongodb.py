"""
MongoDB connection layer using Motor (async).
Call `connect_db()` on startup and `close_db()` on shutdown.
Access collections via `get_collection("name")`.
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from app.config.settings import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

_client: AsyncIOMotorClient | None = None
_db: AsyncIOMotorDatabase | None = None


async def connect_db() -> None:
    global _client, _db
    logger.info("Connecting to MongoDB at %s", settings.mongodb_uri)
    _client = AsyncIOMotorClient(settings.mongodb_uri)
    _db = _client[settings.mongodb_db_name]
    # Ping to verify connection
    await _client.admin.command("ping")
    logger.info("MongoDB connected — database: %s", settings.mongodb_db_name)


async def close_db() -> None:
    global _client
    if _client:
        _client.close()
        logger.info("MongoDB connection closed")


def get_db() -> AsyncIOMotorDatabase:
    if _db is None:
        raise RuntimeError("Database not initialised. Call connect_db() first.")
    return _db


def get_collection(name: str):
    """Convenience shorthand: get_collection('reports')"""
    return get_db()[name]
