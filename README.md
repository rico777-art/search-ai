# SEARCH AI

Professional universal search and AI assistant for Telegram and the web.

## Included

- FastAPI API, SQLite, PostgreSQL-ready SQLAlchemy
- Telegram Bot (Aiogram 3), Telegram Web App authentication, webhook endpoint
- Dark responsive Web App
- Real-provider adapters for Bing Web, Bing Images, YouTube, TMDB, iTunes Music, and public Telegram channels
- OpenAI-compatible AI chat
- Speech-to-text and text-to-speech through OpenAI-compatible audio APIs
- Browser microphone recording and Telegram voice-message handling
- Rights-confirmed Telegram delivery for uploaded files
- Search/chat/history/profile persistence
- Rate limiting, MIME/size-controlled uploads, Telegram initData HMAC validation
- Render deployment files

## Provider setup

Copy `.env.example` to `.env`. Leave providers empty to keep them disabled; never add API keys to frontend code.

| Provider | Environment variable |
|---|---|
| Telegram Bot | `TELEGRAM_BOT_TOKEN` |
| Telegram Web App URL | `TELEGRAM_WEBAPP_URL` |
| Bing Web Search | `WEB_SEARCH_API_KEY` |
| Bing Images | `IMAGE_SEARCH_API_KEY` |
| YouTube Data API | `YOUTUBE_API_KEY` |
| TMDB | `TMDB_API_KEY` |
| OpenAI-compatible AI | `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `AI_MODEL` |
| Speech-to-text and TTS | `SPEECH_TO_TEXT_MODEL`, `TEXT_TO_SPEECH_MODEL`, `TEXT_TO_SPEECH_VOICE` |

Music metadata works through the public iTunes Search API. Telegram search is limited to public channels and validates real public channel usernames; it is not a private or bulk Telegram directory.

AI providers and external APIs are not mocked. If a key is missing or a request fails, the API explicitly reports `disabled` or `error`.

## Local run

Requirements: Python 3.13+.

```powershell
cd search_ai
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/`.

Telegram polling:

```powershell
python -m app
```

For webhook hosting, set `TELEGRAM_BOT_TOKEN` and point the bot webhook to:

`https://<your-render-host>/api/telegram/webhook`

## Tests

```powershell
python -m compileall -q app tests
pytest -q
```

## Render deployment

The included `render.yaml` creates a Web Service and optional free PostgreSQL database. Set secret environment variables in Render. Render supplies `DATABASE_URL`; the application converts PostgreSQL URLs to async SQLAlchemy URLs automatically.

The free-tier service should use Telegram webhook mode so it does not need a continuously running local polling process.

## Voice and file delivery

Voice providers remain disabled until `OPENAI_API_KEY` is configured. `/api/voice/transcribe` accepts a browser or Telegram audio upload and `/api/voice/synthesize` returns MP3 audio.

Telegram delivery is allowed only for uploaded files when `rights_confirmed=true` and a `source_url` is supplied. The platform validates MIME type and a 25 MB application limit before Telegram transfer. Protected or copyrighted media is never downloaded or redistributed.
