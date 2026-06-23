"""
Run this once to create all tables: `python init_db.py` (from the bot/
directory, or `python -m bot.init_db` from the project root).
"""

import asyncio
from shared.database import engine
from shared.models import Base


async def init():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables created.")


if __name__ == "__main__":
    asyncio.run(init())
