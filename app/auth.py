import hashlib
import hmac
import json
from urllib.parse import parse_qsl
from fastapi import Header, HTTPException

from app.config import get_settings


def verify_telegram_init_data(init_data: str, bot_token: str) -> dict:
    if not init_data or not bot_token:
        return {}
    values = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = values.pop("hash", "")
    data_check_string = "\n".join(f"{key}={values[key]}" for key in sorted(values))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    calculated_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated_hash, received_hash):
        raise HTTPException(status_code=401, detail="Invalid Telegram authentication")
    user = values.get("user")
    return json.loads(user) if user else {}


async def get_telegram_user(x_telegram_init_data: str | None = Header(default=None)) -> dict:
    settings = get_settings()
    if not x_telegram_init_data:
        if settings.environment != "production":
            return {}
        raise HTTPException(status_code=401, detail="Telegram authentication required")
    return verify_telegram_init_data(x_telegram_init_data, settings.telegram_bot_token)
