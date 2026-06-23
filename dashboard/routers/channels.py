from fastapi import APIRouter
from pydantic import BaseModel
from shared.database import async_session
from shared.models import ChannelLink

router = APIRouter()


class AddChannelLinkRequest(BaseModel):
    guild_id: str
    source_channel_id: str
    target_channel_id: str
    language: str


@router.get("/")
async def list_channels(guild_id: str | None = None):
    async with async_session() as session:
        query = ChannelLink.__table__.select()
        if guild_id:
            query = query.where(ChannelLink.guild_id == guild_id)
        result = await session.execute(query)
        rows = result.fetchall()
        return [
            {
                "id": r.id,
                "guild_id": r.guild_id,
                "source_channel_id": r.source_channel_id,
                "target_channel_id": r.target_channel_id,
                "language": r.language,
                "webhook_url": r.webhook_url,
            }
            for r in rows
        ]


@router.post("/add")
async def add_channel(payload: AddChannelLinkRequest):
    async with async_session() as session:
        new = ChannelLink(
            guild_id=payload.guild_id,
            source_channel_id=payload.source_channel_id,
            target_channel_id=payload.target_channel_id,
            language=payload.language,
        )
        session.add(new)
        await session.commit()
        return {"status": "added", "id": new.id}


@router.delete("/{link_id}")
async def delete_channel(link_id: int):
    async with async_session() as session:
        await session.execute(
            ChannelLink.__table__.delete().where(ChannelLink.id == link_id)
        )
        await session.commit()
        return {"status": "deleted"}
