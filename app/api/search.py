from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_telegram_user
from app.database import get_db
from app.models import SearchHistory, User
from app.schemas import SearchRequest
from app.services.search_engine import search

router = APIRouter(prefix="/api", tags=["search"])


async def current_user(db: AsyncSession, telegram_user: dict) -> User | None:
    telegram_id = str(telegram_user.get("id")) if telegram_user.get("id") else None
    if not telegram_id:
        return None
    user = (await db.execute(select(User).where(User.telegram_id == telegram_id))).scalar_one_or_none()
    if not user:
        user = User(
            telegram_id=telegram_id,
            username=telegram_user.get("username"),
            display_name=telegram_user.get("first_name"),
        )
        db.add(user)
        await db.flush()
    return user


@router.post("/search")
async def api_search(
    payload: SearchRequest,
    telegram_user: dict = Depends(get_telegram_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.category not in {"auto", "web", "telegram", "youtube", "images", "videos", "music", "movies", "series", "anime", "ai"}:
        raise HTTPException(status_code=400, detail="Invalid category")
    result = await search(payload.query, payload.category, payload.page, payload.limit)
    user = await current_user(db, telegram_user)
    db.add(SearchHistory(
        user_id=user.id if user else None,
        query=payload.query,
        category=payload.category,
        result_count=result["count"],
    ))
    await db.commit()
    return result
