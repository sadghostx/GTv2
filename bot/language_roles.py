"""
Flag-reaction and language-role helpers.

Two related but distinct features live here:

1. Flag reactions on a message -> on-demand translation. A user reacts
   with e.g. 🇫🇷 on any message and the bot replies (or DMs them) with
   that message translated to French. This does NOT change anyone's
   role or channel visibility - it's a lightweight per-message tool.

2. Language roles (assigned via Discord's native onboarding screen,
   per your requirements) -> channel visibility + which language a
   user's posts get treated as "native" in. The bot doesn't assign
   these roles itself (onboarding does), it just reacts to on_member_update
   to know when a role changed, in case future features need that hook.
"""

import discord

# Maps flag emoji -> ISO 639-1 language code for on-demand reaction translation.
# This list covers the languages most commonly requested for Discord
# communities; add more pairs here as needed.
FLAG_TO_LANGUAGE = {
    "🇺🇸": "en",
    "🇬🇧": "en",
    "🇪🇸": "es",
    "🇲🇽": "es",
    "🇫🇷": "fr",
    "🇩🇪": "de",
    "🇮🇹": "it",
    "🇵🇹": "pt",
    "🇧🇷": "pt",
    "🇳🇱": "nl",
    "🇷🇺": "ru",
    "🇯🇵": "ja",
    "🇰🇷": "ko",
    "🇨🇳": "zh-CN",
    "🇹🇼": "zh-TW",
    "🇸🇦": "ar",
    "🇮🇳": "hi",
    "🇹🇷": "tr",
    "🇵🇱": "pl",
    "🇸🇪": "sv",
    "🇻🇳": "vi",
    "🇮🇩": "id",
    "🇬🇷": "el",
}


def language_for_flag(emoji: str) -> str | None:
    return FLAG_TO_LANGUAGE.get(str(emoji))


async def handle_flag_reaction(reaction: discord.Reaction, user: discord.User):
    """
    Called from on_reaction_add. If the reaction emoji is a recognized
    flag, translate the reacted-to message and reply in a thread/reply
    so it doesn't clutter the channel.
    """
    from translator import translate_text  # local import avoids a circular import at module load

    if user.bot:
        return

    lang = language_for_flag(reaction.emoji)
    if not lang:
        return

    message = reaction.message
    if not message.content:
        return

    translated = await translate_text(message.content, lang)
    if translated.strip().lower() == message.content.strip().lower():
        # Nothing meaningful to show (already in that language / translation failed silently)
        return

    try:
        await message.reply(
            f"🌐 Translation ({lang}): {translated}",
            mention_author=False,
        )
    except discord.HTTPException as e:
        print(f"[Flag Reaction Error] could not reply: {e}")
