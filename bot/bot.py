import discord
from discord.ext import commands

from config import TOKEN, COMMAND_PREFIX
from translator import translate_text
from db import (
    get_linked_channels,
    record_mirrored_message,
    is_known_mirrored_message,
    get_mirrors_for_message,
)
from mirroring import (
    ensure_webhook,
    send_webhook,
    edit_webhook_message,
    delete_webhook_message,
)
from language_roles import handle_flag_reaction
from api import start_internal_api

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.reactions = True

bot = commands.Bot(command_prefix=COMMAND_PREFIX, intents=intents)


@bot.event
async def on_ready():
    print(f"[READY] Logged in as {bot.user}")
    await start_internal_api(bot)


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    # Loop prevention: if this message ID is one we already know we
    # created via webhook mirroring, never re-process it. (In practice
    # message.author.bot already filters out webhook-sent messages on
    # most setups, but this is a belt-and-suspenders check for edge
    # cases where a webhook is misconfigured to post as a "user".)
    if await is_known_mirrored_message(message.id):
        return

    source_channel = message.channel.id
    linked = await get_linked_channels(source_channel)

    if linked and message.content:
        for entry in linked:
            target_channel_id = entry["target_channel_id"]
            target_lang = entry["language"]

            target_channel = bot.get_channel(target_channel_id)
            if not target_channel:
                continue

            webhook_url = entry.get("webhook_url")
            if not webhook_url:
                webhook_url = await ensure_webhook(target_channel)

            translated = await translate_text(message.content, target_lang)

            sent = await send_webhook(
                webhook_url=webhook_url,
                username=message.author.display_name,
                avatar_url=(
                    message.author.avatar.url if message.author.avatar else None
                ),
                content=translated,
            )

            if sent and "id" in sent:
                await record_mirrored_message(
                    guild_id=message.guild.id if message.guild else 0,
                    source_message_id=message.id,
                    source_channel_id=message.channel.id,
                    mirrored_message_id=int(sent["id"]),
                    mirrored_channel_id=target_channel_id,
                    language=target_lang,
                )

    await bot.process_commands(message)


@bot.event
async def on_message_edit(before: discord.Message, after: discord.Message):
    if after.author.bot:
        return
    if before.content == after.content:
        return

    mirrors = await get_mirrors_for_message(after.id)
    for mirror in mirrors:
        entry = await get_linked_channels(after.channel.id)
        webhook_url = next(
            (
                e["webhook_url"]
                for e in entry
                if e["target_channel_id"] == mirror["mirrored_channel_id"]
            ),
            None,
        )
        if not webhook_url:
            continue

        translated = await translate_text(after.content, mirror["language"])
        await edit_webhook_message(
            webhook_url=webhook_url,
            message_id=mirror["mirrored_message_id"],
            content=translated,
        )


@bot.event
async def on_message_delete(message: discord.Message):
    mirrors = await get_mirrors_for_message(message.id)
    if not mirrors:
        return

    entry = await get_linked_channels(message.channel.id)
    for mirror in mirrors:
        webhook_url = next(
            (
                e["webhook_url"]
                for e in entry
                if e["target_channel_id"] == mirror["mirrored_channel_id"]
            ),
            None,
        )
        if not webhook_url:
            continue

        await delete_webhook_message(
            webhook_url=webhook_url,
            message_id=mirror["mirrored_message_id"],
        )


@bot.event
async def on_reaction_add(reaction: discord.Reaction, user: discord.User):
    await handle_flag_reaction(reaction, user)


bot.run(TOKEN)
