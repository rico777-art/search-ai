import httpx


async def search(query: str, page: int = 1, limit: int = 20) -> dict:
    try:
        offset = (page - 1) * limit
        async with httpx.AsyncClient(timeout=12) as client:
            response = await client.get(
                "https://itunes.apple.com/search",
                params={"term": query, "media": "music", "entity": "song", "limit": limit, "offset": offset},
            )
            response.raise_for_status()
            data = response.json()
        results = [
            {
                "title": item.get("trackName"),
                "artist": item.get("artistName"),
                "album": item.get("collectionName"),
                "genre": item.get("primaryGenreName"),
                "cover": item.get("artworkUrl100"),
                "preview": item.get("previewUrl"),
                "url": item.get("trackViewUrl"),
                "category": "music",
                "provider": "Apple Music",
            }
            for item in data.get("results", [])
        ]
        return {"category": "music", "status": "ok", "results": results}
    except httpx.HTTPError as exc:
        return {"category": "music", "status": "error", "error": str(exc), "results": []}
