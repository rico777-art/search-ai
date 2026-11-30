from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_telegram_user
from app.database import get_db
from app.models import Chat, ChatMessage, User
from app.schemas import ChatRequest
from app.services.ai_service import chat

router = APIRouter(prefix="/api", tags=["chat"])


async def get_or_create_user(db: AsyncSession, telegram_user: dict) -> User | None:
    telegram_id = str(telegram_user.get("id")) if telegram_user.get("id") else None
    if not telegram_id:
        return None
    user = (await db.execute(select(User).where(User.telegram_id == telegram_id))).scalar_one_or_none()
    if not user:
        user = User(telegram_id=telegram_id, username=telegram_user.get("username"), display_name=telegram_user.get("first_name"))
        db.add(user)
        await db.flush()
    return user


@router.post("/chat")
async def api_chat(
    payload: ChatRequest,
    telegram_user: dict = Depends(get_telegram_user),
    db: AsyncSession = Depends(get_db),
):
    user = await get_or_create_user(db, telegram_user)
    conversation = None
    if payload.chat_id:
        statement = select(Chat).options(selectinload(Chat.messages)).where(Chat.id == payload.chat_id)
        if user:
            statement = statement.where(Chat.user_id == user.id)
        conversation = (await db.execute(statement)).scalar_one_or_none()
        if not conversation:
            raise HTTPException(status_code=404, detail="Chat not found")
    if not conversation:
        conversation = Chat(user_id=user.id if user else None, title=payload.message[:80])
        db.add(conversation)
        await db.flush()

    previous = (
        sorted(conversation.messages, key=lambda item: item.created_at)
        if conversation.messages
        else []
    ) if payload.chat_id else []
    messages = [{"role": item.role, "content": item.content} for item in previous[-20:]]
    messages.append({"role": "user", "content": payload.message})
    try:
        answer = await chat(messages, payload.language)
    except (RuntimeError, KeyError) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    db.add(ChatMessage(chat_id=conversation.id, role="user", content=payload.message))
    db.add(ChatMessage(chat_id=conversation.id, role="assistant", content=answer))
    await db.commit()
    return {"chat_id": conversation.id, "response": answer}


@router.get("/chat/history")
async def chat_history(
    telegram_user: dict = Depends(get_telegram_user),
    db: AsyncSession = Depends(get_db),
):
    user = await get_or_create_user(db, telegram_user)
    if not user:
        return {"chats": []}
    statement = (
        select(Chat)
        .where(Chat.user_id == user.id)
        .options(selectinload(Chat.messages))
        .order_by(Chat.created_at.desc())
    )
    chats = (await db.execute(statement)).scalars().all()
    return {
        "chats": [
            {
                "id": item.id,
                "title": item.title,
                "messages": [{"role": message.role, "content": message.content} for message in sorted(item.messages, key=lambda x: x.created_at)],
            }
            for item in chats
        ]
    }


@router.delete("/chat/{chat_id}")
async def delete_chat(
    chat_id: int,
    telegram_user: dict = Depends(get_telegram_user),
    db: AsyncSession = Depends(get_db),
):
    user = await get_or_create_user(db, telegram_user)
    statement = select(Chat).where(Chat.id == chat_id)
    if user:
        statement = statement.where(Chat.user_id == user.id)
    conversation = (await db.execute(statement)).scalar_one_or_none()
    if not conversation:
        raise HTTPException(status_code=404, detail="Chat not found")
    await db.delete(conversation)
    await db.commit()
    return {"deleted": True}
