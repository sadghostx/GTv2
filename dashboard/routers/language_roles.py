from fastapi import APIRouter
from pydantic import BaseModel
from shared.database import async_session
from shared.models import LanguageRole

router = APIRouter()


class AddLanguageRoleRequest(BaseModel):
    guild_id: str
    role_id: str
    language: str
    flag_emoji: str | None = None


@router.get("/")
async def list_language_roles(guild_id: str | None = None):
    async with async_session() as session:
        query = LanguageRole.__table__.select()
        if guild_id:
            query = query.where(LanguageRole.guild_id == guild_id)
        result = await session.execute(query)
        rows = result.fetchall()
        return [
            {
                "id": r.id,
                "guild_id": r.guild_id,
                "role_id": r.role_id,
                "language": r.language,
                "flag_emoji": r.flag_emoji,
            }
            for r in rows
        ]


@router.post("/add")
async def add_language_role(payload: AddLanguageRoleRequest):
    async with async_session() as session:
        new = LanguageRole(
            guild_id=payload.guild_id,
            role_id=payload.role_id,
            language=payload.language,
            flag_emoji=payload.flag_emoji,
        )
        session.add(new)
        await session.commit()
        return {"status": "added", "id": new.id}


@router.delete("/{link_id}")
async def delete_language_role(link_id: int):
    async with async_session() as session:
        await session.execute(
            LanguageRole.__table__.delete().where(LanguageRole.id == link_id)
        )
        await session.commit()
        return {"status": "deleted"}
