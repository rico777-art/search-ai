from app.services.youtube_search import search as youtube_search


async def search(query: str, page: int = 1, limit: int = 20) -> dict:
    return await youtube_search(query, page, limit)
