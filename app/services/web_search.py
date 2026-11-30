import httpx
from app.config import get_settings


async def search(query: str, page: int = 1, limit: int = 20) -> dict:
    settings = get_settings()
    if not settings.web_search_api_key:
        return {"category": "web", "status": "disabled", "results": []}
    headers = {"Ocp-Apim-Subscription-Key": settings.web_search_api_key}
    params = {"q": query, "count": limit, "offset": (page - 1) * limit, "textDecorations": True}
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.get(settings.web_search_endpoint, params=params, headers=headers)
            response.raise_for_status()
            data = response.json()
        results = [
            {
                "title": item.get("name"),
                "description": item.get("snippet"),
                "url": item.get("url"),
                "source": item.get("displayUrl"),
                "category": "web",
            }
            for item in data.get("webPages", {}).get("value", [])
        ]
        return {"category": "web", "status": "ok", "results": results}
    except httpx.HTTPError as exc:
        return {"category": "web", "status": "error", "error": str(exc), "results": []}
