import httpx
from app.config import get_settings


async def search(query: str, category: str = "movies", page: int = 1, limit: int = 20) -> dict:
    settings = get_settings()
    if not settings.tmdb_api_key:
        return {"category": category, "status": "disabled", "results": []}
    is_anime = category == "anime"
    media_type = "tv" if category in {"series", "anime"} else "movie"
    try:
        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.get(
                f"https://api.themoviedb.org/3/search/{media_type}",
                params={"api_key": settings.tmdb_api_key, "query": query, "page": page, "include_adult": "false"},
            )
            response.raise_for_status()
            data = response.json()
        results = []
        for item in data.get("results", [])[:limit]:
            genres = item.get("genre_ids", [])
            title = item.get("title") if media_type == "movie" else item.get("name")
            origin = item.get("original_language")
            if is_anime and origin not in {"ja", "zh"}:
                continue
            results.append({
                "title": title,
                "description": item.get("overview"),
                "year": (item.get("release_date") or item.get("first_air_date") or "")[:4],
                "rating": item.get("vote_average"),
                "poster": f"https://image.tmdb.org/t/p/w500{item['poster_path']}" if item.get("poster_path") else None,
                "url": f"https://www.themoviedb.org/{media_type}/{item['id']}",
                "category": "anime" if is_anime else category,
                "genres": genres,
                "provider": "TMDB",
            })
        return {"category": category, "status": "ok", "results": results}
    except httpx.HTTPError as exc:
        return {"category": category, "status": "error", "error": str(exc), "results": []}
