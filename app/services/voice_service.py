import httpx
from app.config import get_settings


def status() -> dict:
    settings = get_settings()
    return {
        "speech_to_text": "configured" if settings.openai_api_key else "disabled",
        "text_to_speech": "configured" if settings.openai_api_key else "disabled",
    }


async def transcribe(audio: bytes, filename: str = "voice.ogg", language: str | None = None) -> str:
    settings = get_settings()
    if not settings.openai_api_key:
        raise RuntimeError("VOICE provider is disabled: OPENAI_API_KEY is not configured.")
    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
    data = {"model": settings.speech_to_text_model}
    if language:
        data["language"] = language
    files = {"file": (filename, audio, "application/octet-stream")}
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            f"{settings.openai_base_url.rstrip('/')}/audio/transcriptions",
            headers=headers,
            data=data,
            files=files,
        )
    if response.status_code >= 400:
        raise RuntimeError(f"Speech-to-text provider error: {response.status_code}")
    payload = response.json()
    text = payload.get("text", "").strip()
    if not text:
        raise RuntimeError("Speech-to-text provider returned no text.")
    return text


async def synthesize(text: str) -> bytes:
    settings = get_settings()
    if not settings.openai_api_key:
        raise RuntimeError("VOICE provider is disabled: OPENAI_API_KEY is not configured.")
    if not text.strip():
        raise RuntimeError("Text for speech synthesis cannot be empty.")
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.text_to_speech_model,
        "voice": settings.text_to_speech_voice,
        "input": text[:4096],
        "response_format": "mp3",
    }
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            f"{settings.openai_base_url.rstrip('/')}/audio/speech",
            headers=headers,
            json=payload,
        )
    if response.status_code >= 400:
        raise RuntimeError(f"Text-to-speech provider error: {response.status_code}")
    if not response.content:
        raise RuntimeError("Text-to-speech provider returned empty audio.")
    return response.content
