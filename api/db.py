import os
import asyncpg
from dotenv import load_dotenv

load_dotenv()

_pool = None


async def create_pool():
    global _pool
    _pool = await asyncpg.create_pool(os.getenv("DATABASE_URL"), min_size=2, max_size=10)


async def close_pool():
    if _pool:
        await _pool.close()


async def get_db():
    async with _pool.acquire() as conn:
        yield conn
