"""
Shared database models used by both the bot and the dashboard.

Design notes
------------
- guild_id is stored on every table so a single deployment can serve
  multiple Discord servers without data bleeding between them.
- All Discord snowflake IDs are stored as strings (BigInteger would also
  work, but Discord IDs can exceed 32-bit range and string storage avoids
  any driver-specific overflow issues across SQLite/Postgres).
- CategoryLink and ChannelLink are independent: a CategoryLink lets the
  dashboard create a fully mirrored set of channels in one action, while
  ChannelLink rows are what the bot actually reads at message-time to
  decide where to mirror.
"""

from sqlalchemy.orm import declarative_base
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func,
)

Base = declarative_base()


class Guild(Base):
    """One row per Discord server the bot has been set up in."""

    __tablename__ = "guilds"

    id = Column(Integer, primary_key=True, index=True)
    guild_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)

    # The "base" language of the server - i.e. the language messages are
    # assumed to be written in before translation, unless detected otherwise.
    base_language = Column(String, default="en")

    created_at = Column(DateTime, server_default=func.now())


class LanguageRole(Base):
    """
    Maps a Discord role (assigned via onboarding) to a language code.

    The bot watches for role changes on members and uses this table to
    know which language a given role corresponds to, and which channel
    category that role should be able to see.
    """

    __tablename__ = "language_roles"

    id = Column(Integer, primary_key=True, index=True)
    guild_id = Column(String, index=True, nullable=False)
    role_id = Column(String, index=True, nullable=False)
    language = Column(String, nullable=False)  # ISO 639-1 code, e.g. "es"
    flag_emoji = Column(String, nullable=True)  # e.g. "🇪🇸" for reaction-based UX

    __table_args__ = (UniqueConstraint("guild_id", "role_id", name="uq_guild_role"),)


class CategoryLink(Base):
    """
    A mirrored pair (or group) of categories. One 'source' category and
    one 'target' category per language. Created in bulk by the dashboard's
    'mirror this category' action.
    """

    __tablename__ = "category_links"

    id = Column(Integer, primary_key=True, index=True)
    guild_id = Column(String, index=True, nullable=False)
    source_category_id = Column(String, index=True, nullable=False)
    target_category_id = Column(String, index=True, nullable=False)
    language = Column(String, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class ChannelLink(Base):
    """
    A single mirrored channel pair. This is the row the bot actually
    queries on every message to decide where (and into what language)
    to mirror content.

    parent_category_link_id ties a channel back to the bulk category
    mirror operation that created it, if any (nullable, since channels
    can also be linked individually via the dashboard).
    """

    __tablename__ = "channel_links"

    id = Column(Integer, primary_key=True, index=True)
    guild_id = Column(String, index=True, nullable=False)
    source_channel_id = Column(String, index=True, nullable=False)
    target_channel_id = Column(String, index=True, nullable=False)
    language = Column(String, nullable=False)
    webhook_url = Column(String, nullable=True)
    webhook_id = Column(String, nullable=True)

    parent_category_link_id = Column(
        Integer, ForeignKey("category_links.id"), nullable=True
    )

    # Used to prevent re-mirroring a message that was itself produced by
    # a mirror (loop prevention), see bot/mirroring.py
    is_mirror_source = Column(Boolean, default=True)

    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            "source_channel_id", "target_channel_id", name="uq_source_target"
        ),
    )


class MirroredMessage(Base):
    """
    Tracks the relationship between an original message and the copies
    the bot created via webhook, so that edits/deletes on the original
    can be propagated, and so the bot can recognize and ignore its own
    mirrored output (loop prevention).
    """

    __tablename__ = "mirrored_messages"

    id = Column(Integer, primary_key=True, index=True)
    guild_id = Column(String, index=True, nullable=False)
    source_message_id = Column(String, index=True, nullable=False)
    source_channel_id = Column(String, index=True, nullable=False)
    mirrored_message_id = Column(String, index=True, nullable=False)
    mirrored_channel_id = Column(String, index=True, nullable=False)
    language = Column(String, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
