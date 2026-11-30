from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_telegram_user
from app.database import get_db
from app.models import SearchHistory, User
from app.api.chat import get_or_create_user

router = APIRouter(prefix="/api", tags=["profile"])


@router.get("/history")
async def history(
    limit: int = 50,
    telegram_user: dict = Depends(get_telegram_user),
    db: AsyncSession = Depends(get_db),
):
    user = await get_or_create_user(db, telegram_user)
    statement = select(SearchHistory).order_by(SearchHistory.created_at.desc()).limit(min(limit, 100))
    if user:
        statement = statement.where(SearchHistory.user_id == user.id)
    items = (await db.execute(statement)).scalars().all()
    return {"history": [
        {"id": item.id, "query": item.query, "category": item.category, "result_count": item.result_count}
        for item in items
    ]}


@router.get("/profile")
async def profile(
    telegram_user: dict = Depends(get_telegram_user),
    db: AsyncSession = Depends(get_db),
):
    user = await get_or_create_user(db, telegram_user)
    search_count = 0
    if user:
        search_count = (await db.execute(
            select(func.count()).select_from(SearchHistory).where(SearchHistory.user_id == user.id)
        )).scalar() or 0
    return {
        "user": {
            "username": user.username if user else None,
            "display_name": user.display_name if user else None,
        },
        "search_count": search_count,
    }
