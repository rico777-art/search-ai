from app.config import get_settings
from app.services import web_search, image_search, youtube_search, movie_search, music_search
from app.services.telegram_search import TelegramSearchProvider


CATEGORIES = {"web", "telegram", "youtube", "images", "videos", "music", "movies", "series", "anime", "ai"}


def detect_categories(query: str) -> list[str]:
    text = query.lower()
    categories: list[str] = []
    rules = {
        "youtube": ("youtube", "video", "video"),
        "images": ("image", "rasm", "фото", "picture", "wallpaper"),
        "music": ("music", "song", "qo'shiq", "qo‘shiq", "музыка", "mp3"),
        "anime": ("anime", "donghua", "аниме"),
        "series": ("series", "serial", "сериал", "episode"),
        "movies": ("movie", "film", "kino", "фильм", "cinema"),
        "telegram": ("telegram", "kanal", "channel", "группа", "group"),
    }
    for category, words in rules.items():
        if any(word in text for word in words):
            categories.append(category)
    if not categories:
        categories = ["web"]
    return categories


async def search(query: str, category: str = "auto", page: int = 1, limit: int = 20) -> dict:
    categories = [category] if category != "auto" and category in CATEGORIES else detect_categories(query)
    providers = []
    for item in categories:
        if item == "web":
            providers.append(web_search.search(query, page, limit))
        elif item == "images":
            providers.append(image_search.search(query, page, limit))
        elif item == "youtube":
            providers.append(youtube_search.search(query, page, limit))
        elif item in {"movies", "series", "anime"}:
            providers.append(movie_search.search(query, item, page, limit))
        elif item == "music":
            providers.append(music_search.search(query, page, limit))
        elif item == "telegram":
            providers.append(TelegramSearchProvider().search(query, limit))
        elif item == "videos":
            providers.append(youtube_search.search(query, page, limit))
        elif item == "ai":
            providers.append(web_search.search(query, page, limit))

    import asyncio
    groups = await asyncio.gather(*providers) if providers else []
    results = []
    statuses = []
    for group in groups:
        statuses.append({"category": group["category"], "status": group["status"]})
        results.extend(group["results"])
    return {"query": query, "categories": categories, "count": len(results), "statuses": statuses, "results": results[:limit]}
