from aiogram import Router, F
from aiogram.filters import Command, CommandStart
from aiogram.exceptions import TelegramAPIError
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, BufferedInputFile

from app.config import get_settings
from app.services.search_engine import search
from app.services.ai_service import chat
from app.services.voice_service import transcribe, synthesize

router = Router()


def main_keyboard() -> InlineKeyboardMarkup:
    settings = get_settings()
    rows = [
        [InlineKeyboardButton(text="🔎 Search", callback_data="search")],
        [InlineKeyboardButton(text="💬 AI Chat", callback_data="chat")],
    ]
    if settings.telegram_webapp_url:
        rows.append([InlineKeyboardButton(text="🌐 Open SEARCH AI", web_app={"url": settings.telegram_webapp_url})])
    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "Welcome to SEARCH AI.\nChoose an action or send /search <query>.",
        reply_markup=main_keyboard(),
    )


@router.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "/search <query> - Search real sources\n"
        "/chat <message> - Ask AI\n"
        "/history - Show recent user interaction tip\n"
        "/cancel - Cancel current operation",
    )


@router.message(Command("search"))
async def search_command(message: Message):
    query = message.text.partition(" ")[2].strip() if message.text else ""
    if not query:
        await message.answer("Usage: /search <query>")
        return
    await message.answer("Searching…")
    data = await search(query, "auto", 1, 5)
    if not data["results"]:
        unavailable = ", ".join(
            f"{item['category']}={item['status']}"
            for item in data["statuses"]
        )
        await message.answer(f"No results. Provider status: {unavailable}")
        return
    chunks = []
    for item in data["results"]:
        chunks.append(
            f"<b>{item.get('title') or 'Untitled'}</b>\n"
            f"{item.get('description') or ''}\n"
            f"{item.get('url') or ''}"
        )
    await message.answer("\n\n".join(chunks[:5]), disable_web_page_preview=True)


@router.message(Command("chat"))
async def chat_command(message: Message):
    query = message.text.partition(" ")[2].strip() if message.text else ""
    if not query:
        await message.answer("Usage: /chat <message>")
        return
    await message.answer("Thinking…")
    try:
        answer = await chat([{"role": "user", "content": query}], "uz")
    except RuntimeError as exc:
        await message.answer(str(exc))
        return
    await message.answer(answer)


@router.message(Command("history"))
async def history(message: Message):
    await message.answer("Open the Web App for full search and chat history.")


@router.message(Command("cancel"))
async def cancel(message: Message):
    await message.answer("No active operation to cancel.")


@router.message(F.voice)
async def voice_message(message: Message):
    settings = get_settings()
    if not settings.openai_api_key:
        await message.answer("Voice AI is disabled: OPENAI_API_KEY is not configured.")
        return
    await message.answer("Processing voice…")
    try:
        file = await message.bot.get_file(message.voice.file_id)
        if not file.file_path:
            raise RuntimeError("Telegram did not provide a voice file path.")
        downloaded = await message.bot.download(file)
        if not downloaded:
            raise RuntimeError("Could not download the voice message.")
        if hasattr(downloaded, "read"):
            audio = downloaded.read()
        else:
            audio = bytes(downloaded)
        text = await transcribe(audio, "voice.ogg")
        answer = await chat([{"role": "user", "content": text}], "uz")
        mp3 = await synthesize(answer)
        await message.answer(f"Recognized: {text}")
        await message.answer_voice(
            voice=BufferedInputFile(mp3, filename="answer.mp3"),
            caption=answer[:1024],
        )
    except (RuntimeError, TelegramAPIError) as exc:
        await message.answer(f"Voice AI error: {str(exc)}")


@router.message(F.text)
async def fallback(message: Message):
    await message.answer("Use /search <query> or /chat <message>.")
