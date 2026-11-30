import pytest

from app.services.voice_service import status, transcribe, synthesize


def test_voice_status_has_explicit_modes():
    result = status()
    assert result["speech_to_text"] in {"configured", "disabled"}
    assert result["text_to_speech"] in {"configured", "disabled"}


@pytest.mark.asyncio
async def test_transcription_requires_api_key(monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "openai_api_key", "")
    with pytest.raises(RuntimeError, match="disabled"):
        await transcribe(b"voice", "voice.ogg")


@pytest.mark.asyncio
async def test_synthesis_requires_api_key(monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "openai_api_key", "")
    with pytest.raises(RuntimeError, match="disabled"):
        await synthesize("Hello")
