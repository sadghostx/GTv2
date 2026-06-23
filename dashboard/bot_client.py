"""
Client for calling the bot process's internal API (see bot/api.py).

The dashboard never talks to Discord directly for anything that needs
a live gateway connection or guild-state lookups (member lists, role
lists, category lists, creating channels) - it always goes through the
bot, which is the only process holding the actual Discord connection.
"""

import os
import httpx

BOT_INTERNAL_URL = os.getenv("BOT_INTERNAL_URL", "http://localhost:8081")
INTERNAL_API_SECRET = os.getenv("INTERNAL_API_SECRET")


def _headers():
    return {"X-Internal-Secret": INTERNAL_API_SECRET or ""}


async def list_guilds():
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{BOT_INTERNAL_URL}/internal/guilds", headers=_headers())
        resp.raise_for_status()
        return resp.json()["guilds"]


async def list_categories(guild_id: str):
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{BOT_INTERNAL_URL}/internal/categories",
            params={"guild_id": guild_id},
            headers=_headers(),
        )
        resp.raise_for_status()
        return resp.json()["categories"]


async def list_roles(guild_id: str):
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{BOT_INTERNAL_URL}/internal/roles",
            params={"guild_id": guild_id},
            headers=_headers(),
        )
        resp.raise_for_status()
        return resp.json()["roles"]


async def duplicate_category(guild_id: str, source_category_id: str, target_language: str, language_label: str | None = None):
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            f"{BOT_INTERNAL_URL}/internal/category/duplicate",
            json={
                "guild_id": guild_id,
                "source_category_id": source_category_id,
                "target_language": target_language,
                "language_label": language_label,
            },
            headers=_headers(),
        )
        return resp.json(), resp.status_code


async def restrict_category(guild_id: str, category_id: str, role_id: str):
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            f"{BOT_INTERNAL_URL}/internal/category/restrict",
            json={
                "guild_id": guild_id,
                "category_id": category_id,
                "role_id": role_id,
            },
            headers=_headers(),
        )
        return resp.json(), resp.status_code


async def bot_health():
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(f"{BOT_INTERNAL_URL}/internal/health")
            return resp.json()
        except Exception:
            return {"status": "unreachable", "ready": False}
