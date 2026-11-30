from aiogram import Bot, Dispatcher

from app.config import get_settings
from app.handlers import router


def create_bot() -> Bot | None:
    token = get_settings().telegram_bot_token
    return Bot(token=token) if token else None


def create_dispatcher() -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    return dispatcher


async def run_polling() -> None:
    bot = create_bot()
    if not bot:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")
    dispatcher = create_dispatcher()
    await dispatcher.start_polling(bot)
