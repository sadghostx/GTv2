from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from dashboard import bot_client

router = APIRouter()


class DuplicateCategoryRequest(BaseModel):
    guild_id: str
    source_category_id: str
    target_language: str
    language_label: str | None = None


class RestrictCategoryRequest(BaseModel):
    guild_id: str
    category_id: str
    role_id: str


@router.post("/duplicate")
async def duplicate_category(payload: DuplicateCategoryRequest):
    result, status = await bot_client.duplicate_category(
        guild_id=payload.guild_id,
        source_category_id=payload.source_category_id,
        target_language=payload.target_language,
        language_label=payload.language_label,
    )
    if status != 200:
        raise HTTPException(status_code=status, detail=result.get("error", "Unknown error"))
    return result


@router.post("/restrict")
async def restrict_category(payload: RestrictCategoryRequest):
    result, status = await bot_client.restrict_category(
        guild_id=payload.guild_id,
        category_id=payload.category_id,
        role_id=payload.role_id,
    )
    if status != 200:
        raise HTTPException(status_code=status, detail=result.get("error", "Unknown error"))
    return result


@router.get("/categories")
async def get_categories(guild_id: str):
    return await bot_client.list_categories(guild_id)


@router.get("/roles")
async def get_roles(guild_id: str):
    return await bot_client.list_roles(guild_id)
