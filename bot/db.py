"""
Data access functions used by the bot at runtime.

Kept deliberately thin: each function does one query and returns plain
dicts/lists rather than ORM objects, so call sites in bot.py don't need
to worry about detached-instance errors after the session closes.
"""

from shared.database import async_session
from shared.models import ChannelLink, LanguageRole, MirroredMessage


async def get_linked_channels(source_channel_id: int):
    """All channels that `source_channel_id` should mirror into."""
    async with async_session() as session:
        result = await session.execute(
            ChannelLink.__table__.select().where(
                ChannelLink.source_channel_id == str(source_channel_id)
            )
        )
        rows = result.fetchall()
        return [
            {
                "id": r.id,
                "target_channel_id": int(r.target_channel_id),
                "language": r.language,
                "webhook_url": r.webhook_url,
            }
            for r in rows
        ]


async def set_channel_webhook(link_id: int, webhook_url: str, webhook_id: str):
    async with async_session() as session:
        await session.execute(
            ChannelLink.__table__.update()
            .where(ChannelLink.id == link_id)
            .values(webhook_url=webhook_url, webhook_id=webhook_id)
        )
        await session.commit()


async def get_language_roles(guild_id: int):
    """All language-role mappings configured for a guild."""
    async with async_session() as session:
        result = await session.execute(
            LanguageRole.__table__.select().where(
                LanguageRole.guild_id == str(guild_id)
            )
        )
        rows = result.fetchall()
        return [
            {
                "role_id": int(r.role_id),
                "language": r.language,
                "flag_emoji": r.flag_emoji,
            }
            for r in rows
        ]


async def get_language_for_role(guild_id: int, role_id: int):
    async with async_session() as session:
        result = await session.execute(
            LanguageRole.__table__.select().where(
                LanguageRole.guild_id == str(guild_id),
                LanguageRole.role_id == str(role_id),
            )
        )
        row = result.fetchone()
        return row.language if row else None


async def record_mirrored_message(
    guild_id: int,
    source_message_id: int,
    source_channel_id: int,
    mirrored_message_id: int,
    mirrored_channel_id: int,
    language: str,
):
    async with async_session() as session:
        entry = MirroredMessage(
            guild_id=str(guild_id),
            source_message_id=str(source_message_id),
            source_channel_id=str(source_channel_id),
            mirrored_message_id=str(mirrored_message_id),
            mirrored_channel_id=str(mirrored_channel_id),
            language=language,
        )
        session.add(entry)
        await session.commit()


async def get_mirrors_for_message(source_message_id: int):
    """Find all mirrored copies of a given source message (for edit/delete propagation)."""
    async with async_session() as session:
        result = await session.execute(
            MirroredMessage.__table__.select().where(
                MirroredMessage.source_message_id == str(source_message_id)
            )
        )
        rows = result.fetchall()
        return [
            {
                "mirrored_message_id": int(r.mirrored_message_id),
                "mirrored_channel_id": int(r.mirrored_channel_id),
                "language": r.language,
            }
            for r in rows
        ]


async def is_known_mirrored_message(message_id: int):
    """
    Returns True if `message_id` is itself a message the bot created via
    webhook mirroring. Used to prevent infinite mirror loops if two
    channels are ever (mis)configured to mirror into each other.
    """
    async with async_session() as session:
        result = await session.execute(
            MirroredMessage.__table__.select().where(
                MirroredMessage.mirrored_message_id == str(message_id)
            )
        )
        return result.fetchone() is not None
