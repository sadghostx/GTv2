"""
Mirroring logic: webhook lifecycle + sending/editing/deleting mirrored
messages.

Loop prevention: every message the bot sends via webhook is recorded in
the mirrored_messages table (see db.record_mirrored_message). Before
mirroring any incoming message, bot.py checks db.is_known_mirrored_message
to make sure we're not about to re-mirror a message that the bot itself
created - this is what stops an accidental circular mirror config (A -> B
and B -> A) from looping forever.
"""

import aiohttp
import discord

from shared.database import async_session
from shared.models import ChannelLink


async def ensure_webhook(channel: discord.TextChannel) -> str:
    """
    Returns a usable webhook URL for `channel`, creating one (named so
    it's identifiable as belonging to this bot) if none exists yet.
    """
    hooks = await channel.webhooks()
    bot_hook = next((h for h in hooks if h.name == "GhostTranslate Mirror"), None)
    if bot_hook:
        return bot_hook.url

    new_hook = await channel.create_webhook(name="GhostTranslate Mirror")

    async with async_session() as session:
        await session.execute(
            ChannelLink.__table__.update()
            .where(ChannelLink.target_channel_id == str(channel.id))
            .values(webhook_url=new_hook.url, webhook_id=str(new_hook.id))
        )
        await session.commit()

    return new_hook.url


async def send_webhook(
    webhook_url: str, username: str, avatar_url: str, content: str
) -> dict | None:
    """
    Sends a message through a webhook and returns the created message's
    JSON (so callers can record its ID for later edit/delete propagation).

    Uses ?wait=true so Discord returns the message object instead of a
    bare 204 No Content.
    """
    async with aiohttp.ClientSession() as session:
        payload = {
            "username": username,
            "avatar_url": avatar_url,
            "content": content,
        }
        async with session.post(
            f"{webhook_url}?wait=true", json=payload
        ) as response:
            if response.status not in (200, 201):
                body = await response.text()
                print(f"[Webhook Error] status={response.status} body={body}")
                return None
            return await response.json()


async def edit_webhook_message(webhook_url: str, message_id: int, content: str):
    async with aiohttp.ClientSession() as session:
        url = f"{webhook_url}/messages/{message_id}"
        async with session.patch(url, json={"content": content}) as response:
            if response.status not in (200, 204):
                body = await response.text()
                print(f"[Webhook Edit Error] status={response.status} body={body}")


async def delete_webhook_message(webhook_url: str, message_id: int):
    async with aiohttp.ClientSession() as session:
        url = f"{webhook_url}/messages/{message_id}"
        async with session.delete(url) as response:
            if response.status not in (200, 204):
                body = await response.text()
                print(f"[Webhook Delete Error] status={response.status} body={body}")
