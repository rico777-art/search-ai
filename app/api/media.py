import mimetypes
import re
import uuid
from pathlib import Path
from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from aiogram.types import BufferedInputFile

from app.auth import get_telegram_user
from app.bot import create_bot
from app.config import get_settings
from app.services import music_search, movie_search, image_search, video_search
from app.services.voice_service import synthesize, transcribe

router = APIRouter(prefix="/api", tags=["media"])


class DeliveryRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    chat_id: int
    source_url: str = Field(min_length=1, max_length=2000)
    rights_confirmed: bool = False


@router.get("/music")
async def music(q: str, page: int = 1, limit: int = 20):
    return await music_search.search(q, page, limit)


@router.get("/movies")
async def movies(q: str, category: str = "movies", page: int = 1, limit: int = 20):
    if category not in {"movies", "series", "anime"}:
        raise HTTPException(status_code=400, detail="Invalid media category")
    return await movie_search.search(q, category, page, limit)


@router.get("/images")
async def images(q: str, page: int = 1, limit: int = 20):
    return await image_search.search(q, page, limit)


@router.get("/videos")
async def videos(q: str, page: int = 1, limit: int = 20):
    return await video_search.search(q, page, limit)


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    telegram_user: dict = Depends(get_telegram_user),
):
    settings = get_settings()
    mime = file.content_type or mimetypes.guess_type(file.filename or "")[0]
    if mime not in settings.allowed_mime_types:
        raise HTTPException(status_code=415, detail="File MIME type is not allowed")
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", file.filename or "upload")
    upload_dir = Path("uploads")
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}_{safe_name}"
    destination = upload_dir / safe_name
    size = 0
    with destination.open("xb") as output:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > settings.max_upload_bytes:
                output.close()
                destination.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="File is too large")
            output.write(chunk)
    return {"filename": safe_name, "size": size, "mime": mime}


@router.post("/voice/transcribe")
async def voice_transcribe(
    file: UploadFile = File(...),
    language: str | None = None,
    telegram_user: dict = Depends(get_telegram_user),
):
    if file.size is not None and file.size > get_settings().max_upload_bytes:
        raise HTTPException(status_code=413, detail="Voice file is too large")
    audio = await file.read(get_settings().max_upload_bytes + 1)
    if len(audio) > get_settings().max_upload_bytes:
        raise HTTPException(status_code=413, detail="Voice file is too large")
    try:
        text = await transcribe(audio, file.filename or "voice.ogg", language)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"text": text}


@router.post("/voice/synthesize")
async def voice_synthesize(
    payload: dict,
    telegram_user: dict = Depends(get_telegram_user),
):
    text = payload.get("text")
    if not isinstance(text, str) or not text.strip():
        raise HTTPException(status_code=400, detail="text is required")
    try:
        audio = await synthesize(text)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return StreamingResponse(BytesIO(audio), media_type="audio/mpeg")


@router.post("/delivery/telegram")
async def deliver_user_upload(
    payload: DeliveryRequest,
    telegram_user: dict = Depends(get_telegram_user),
):
    if not payload.rights_confirmed:
        raise HTTPException(
            status_code=400,
            detail="rights_confirmed must be true; copyrighted or unlicensed material is not allowed",
        )
    settings = get_settings()
    if not settings.telegram_bot_token:
        raise HTTPException(status_code=503, detail="Telegram bot is disabled")

    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", payload.filename)
    uploads = (Path("uploads")).resolve()
    target = (uploads / safe_name).resolve()
    if target.parent != uploads or not target.is_file():
        raise HTTPException(status_code=404, detail="Uploaded file not found")
    size = target.stat().st_size
    if size > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File exceeds delivery size limit")
    mime = mimetypes.guess_type(target.name)[0]
    if mime not in settings.allowed_mime_types:
        raise HTTPException(status_code=415, detail="File MIME type is not allowed")

    bot = create_bot()
    if not bot:
        raise HTTPException(status_code=503, detail="Telegram bot is disabled")
    try:
        media = BufferedInputFile(target.read_bytes(), filename=target.name)
        await bot.send_document(
            chat_id=payload.chat_id,
            document=media,
            caption=f"Source: {payload.source_url}",
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Telegram delivery failed: {str(exc)}") from exc
    finally:
        await bot.session.close()
    return {"delivered": True, "filename": target.name, "size": size}
