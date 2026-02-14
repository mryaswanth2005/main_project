"""
Database connection management for PostgreSQL (async) and MongoDB.
"""
from typing import AsyncGenerator, Optional
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from motor.motor_asyncio import AsyncIOMotorClient
from config import settings


# ── PostgreSQL (Structured Data) ──────────────────────────
engine = create_async_engine(settings.DATABASE_URL, echo=False, pool_size=20)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session


async def init_postgres():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# ── MongoDB (Reasoning Traces & Unstructured) ────────────
mongo_client: Optional[AsyncIOMotorClient] = None
mongo_db = None


async def init_mongo():
    global mongo_client, mongo_db
    mongo_client = AsyncIOMotorClient(settings.MONGO_URL)
    mongo_db = mongo_client[settings.MONGO_DB_NAME]
    # Create indexes for efficient querying
    await mongo_db.reasoning_traces.create_index([("student_id", 1), ("timestamp", -1)])
    await mongo_db.task_outcomes.create_index([("student_id", 1), ("task_id", 1)])
    await mongo_db.evolution_logs.create_index([("agent_type", 1), ("iteration", -1)])


def get_mongo():
    return mongo_db


async def close_connections():
    await engine.dispose()
    if mongo_client:
        mongo_client.close()
