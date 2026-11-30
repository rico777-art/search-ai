import httpx
from app.config import get_settings


async def search(query: str, page: int = 1, limit: int = 20) -> dict:
    settings = get_settings()
    if not settings.youtube_api_key:
        return {"category": "youtube", "status": "disabled", "results": []}
    params = {
        "key": settings.youtube_api_key,
        "q": query,
        "part": "snippet",
        "type": "video",
        "maxResults": limit,
        "pageToken": page if page == 1 else str(page),
    }
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.get("https://www.googleapis.com/youtube/v3/search", params=params)
            response.raise_for_status()
            data = response.json()
        results = []
        for item in data.get("items", []):
            video_id = item["id"].get("videoId")
            if not video_id:
                continue
            snippet = item["snippet"]
            results.append({
                "title": snippet.get("title"),
                "description": snippet.get("description"),
                "url": f"https://www.youtube.com/watch?v={video_id}",
                "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url"),
                "channel": snippet.get("channelTitle"),
                "published": snippet.get("publishedAt"),
                "category": "youtube",
                "provider": "YouTube",
            })
        return {"category": "youtube", "status": "ok", "results": results}
    except httpx.HTTPError as exc:
        return {"category": "youtube", "status": "error", "error": str(exc), "results": []}
