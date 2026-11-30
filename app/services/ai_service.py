import httpx
from app.config import get_settings


async def chat(messages: list[dict], language: str = "uz") -> str:
    settings = get_settings()
    if not settings.openai_api_key:
        return "AI provider is disabled: OPENAI_API_KEY is not configured."
    system = "You are SEARCH AI. Respond accurately. Never fabricate unavailable facts or citations."
    if language == "uz":
        system += " Respond primarily in Uzbek."
    elif language == "ru":
        system += " Respond primarily in Russian."
    payload = {
        "model": settings.ai_model,
        "messages": [{"role": "system", "content": system}, *messages],
        "temperature": 0.7,
    }
    headers = {"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(f"{settings.openai_base_url.rstrip('/')}/chat/completions", headers=headers, json=payload)
        if response.status_code >= 400:
            raise RuntimeError(f"AI provider error: {response.status_code}")
        data = response.json()
    return data["choices"][0]["message"]["content"]
