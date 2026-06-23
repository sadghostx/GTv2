"""
Category/channel mirroring (duplication) logic.

This used to live in the dashboard as its own discord.Client, which is
broken: you can't run two separate Discord client connections (one in
the bot process, one in the dashboard process) against the same bot
token reliably, and the dashboard has no business holding gateway
permissions. Instead, the dashboard calls the bot's internal HTTP API
(see bot/api.py) which runs this code using the bot's single, already-
connected client.
"""

import discord
from shared.database import async_session
from shared.models import ChannelLink, CategoryLink


async def duplicate_category(
    client: discord.Client,
    guild_id: int,
    source_category_id: int,
    target_language: str,
    language_label: str | None = None,
):
    """
    Creates a new category that mirrors `source_category_id`, with one
    new text channel per existing channel in the source category, and
    registers ChannelLink rows so the bot will mirror messages between
    each source/target pair going forward.

    Returns a dict describing what was created, or an {"error": ...}
    dict if something didn't check out.
    """
    guild = client.get_guild(guild_id)
    if not guild:
        return {"error": "Bot is not in that guild (or guild_id is wrong)."}

    source_category = discord.utils.get(guild.categories, id=source_category_id)
    if not source_category:
        return {"error": "Source category not found in that guild."}

    suffix = language_label or target_language.upper()
    new_category = await guild.create_category(f"{source_category.name} ({suffix})")

    created_channels = []

    async with async_session() as session:
        cat_link = CategoryLink(
            guild_id=str(guild_id),
            source_category_id=str(source_category.id),
            target_category_id=str(new_category.id),
            language=target_language,
        )
        session.add(cat_link)
        await session.flush()  # get cat_link.id before commit

        for channel in source_category.text_channels:
            new_channel = await guild.create_text_channel(
                channel.name,
                category=new_category,
                topic=channel.topic,
            )

            link = ChannelLink(
                guild_id=str(guild_id),
                source_channel_id=str(channel.id),
                target_channel_id=str(new_channel.id),
                language=target_language,
                parent_category_link_id=cat_link.id,
            )
            session.add(link)

            created_channels.append(
                {
                    "source_channel_id": str(channel.id),
                    "source_channel_name": channel.name,
                    "target_channel_id": str(new_channel.id),
                    "target_channel_name": new_channel.name,
                }
            )

        await session.commit()

    return {
        "status": "ok",
        "source_category_id": str(source_category.id),
        "target_category_id": str(new_category.id),
        "target_category_name": new_category.name,
        "language": target_language,
        "channels": created_channels,
    }


async def restrict_category_to_role(
    client: discord.Client,
    guild_id: int,
    category_id: int,
    role_id: int,
):
    """
    Sets channel permission overwrites so that only members with
    `role_id` (and admins) can see the channels in `category_id`.
    Used so that, per your requirement, users only see the language
    section matching the role they got from onboarding.
    """
    guild = client.get_guild(guild_id)
    if not guild:
        return {"error": "Bot is not in that guild."}

    category = discord.utils.get(guild.categories, id=category_id)
    if not category:
        return {"error": "Category not found."}

    role = guild.get_role(role_id)
    if not role:
        return {"error": "Role not found."}

    # Hide from @everyone, reveal to the matching language role.
    everyone_overwrite = discord.PermissionOverwrite(view_channel=False)
    role_overwrite = discord.PermissionOverwrite(view_channel=True)

    await category.set_permissions(guild.default_role, overwrite=everyone_overwrite)
    await category.set_permissions(role, overwrite=role_overwrite)

    for channel in category.channels:
        await channel.edit(sync_permissions=True)

    return {"status": "ok", "category_id": str(category_id), "role_id": str(role_id)}
