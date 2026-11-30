from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=Path(__file__).resolve().parents[1] / ".env", extra="ignore")

    app_name: str = "SEARCH AI"
    environment: str = "development"
    database_url: str = "sqlite+aiosqlite:///./search_ai.db"

    telegram_bot_token: str = ""
    telegram_webapp_url: str = ""

    web_search_api_key: str = ""
    web_search_endpoint: str = "https://api.bing.microsoft.com/v7.0/search"
    image_search_api_key: str = ""
    youtube_api_key: str = ""
    tmdb_api_key: str = ""
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    speech_api_key: str = ""
    speech_to_text_model: str = "whisper-1"
    text_to_speech_model: str = "tts-1"
    text_to_speech_voice: str = "alloy"
    music_api_key: str = ""

    cors_origins: str = "*"
    allowed_file_types: str = "image/jpeg,image/png,image/webp,audio/mpeg,audio/ogg,video/mp4"
    max_upload_bytes: int = 25 * 1024 * 1024
    max_requests_per_minute: int = 60

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def allowed_mime_types(self) -> set[str]:
        return {item.strip() for item in self.allowed_file_types.split(",") if item.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
