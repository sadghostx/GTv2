"""
Shared async database engine + session factory.

Important: this module does NOT import from `bot.config` or any other
sibling package. Both the bot process and the dashboard process import
this module directly, so it must be able to stand alone and load its
own configuration from the environment.
"""

import os
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Add it to your .env file or your "
        "hosting platform's environment variables. Example for Supabase/"
        "Postgres: postgresql+asyncpg://user:password@host:5432/dbname"
    )

# asyncpg (Postgres) needs the '+asyncpg' driver marker in the URL.
# If someone pastes a plain "postgresql://..." URL (e.g. straight from
# Supabase), normalize it so SQLAlchemy picks the async driver.
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
)

async_session = sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession,
)
