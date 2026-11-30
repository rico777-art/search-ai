import httpx
from app.config import get_settings


async def search(query: str, page: int = 1, limit: int = 20) -> dict:
    settings = get_settings()
    if not settings.image_search_api_key:
        return {"category": "images", "status": "disabled", "results": []}
    headers = {"Ocp-Apim-Subscription-Key": settings.image_search_api_key}
    params = {"q": query, "count": limit, "offset": (page - 1) * limit, "safeSearch": "Moderate"}
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.get("https://api.bing.microsoft.com/v7.0/images/search", params=params, headers=headers)
            response.raise_for_status()
            data = response.json()
        results = [
            {
                "title": item.get("name"),
                "description": item.get("hostPageDisplayUrl"),
                "url": item.get("hostPageUrl"),
                "preview": item.get("thumbnailUrl"),
                "image": item.get("contentUrl"),
                "source": item.get("hostPageDisplayUrl"),
                "width": item.get("width"),
                "height": item.get("height"),
                "category": "images",
            }
            for item in data.get("value", [])
        ]
        return {"category": "images", "status": "ok", "results": results}
    except httpx.HTTPError as exc:
        return {"category": "images", "status": "error", "error": str(exc), "results": []}
