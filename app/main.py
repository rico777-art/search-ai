from contextlib import asynccontextmanager
from pathlib import Path
import time
from collections import defaultdict, deque

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import init_db
import app.models
from app.api.search import router as search_router
from app.api.chat import router as chat_router
from app.api.media import router as media_router
from app.api.profile import router as profile_router
from app.bot import create_bot, create_dispatcher


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="SEARCH AI", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

requests_by_ip: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window = requests_by_ip[ip]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= settings.max_requests_per_minute:
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
    window.append(now)
    return await call_next(request)


app.include_router(search_router)
app.include_router(chat_router)
app.include_router(media_router)
app.include_router(profile_router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "app": "SEARCH AI", "environment": settings.environment}


@app.get("/api/voice/status")
async def voice_status():
    from app.services.voice_service import status
    return status()


bot = create_bot()
dispatcher = create_dispatcher()


@app.post("/api/telegram/webhook")
async def telegram_webhook(request: Request):
    if not bot:
        return {"disabled": True}
    from aiogram.types import Update
    update = Update.model_validate(await request.json())
    await dispatcher.feed_update(bot, update)
    return {"ok": True}


webapp_dir = Path(__file__).resolve().parents[1] / "webapp"
if webapp_dir.exists():
    app.mount("/assets", StaticFiles(directory=webapp_dir / "assets"), name="assets")


@app.get("/", include_in_schema=False)
async def webapp():
    index = webapp_dir / "index.html"
    if index.exists():
        return FileResponse(index)
    return {"detail": "Web App build not found"}
