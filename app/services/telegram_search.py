import re
from urllib.parse import quote
import httpx


class TelegramSearchProvider:
    async def search(self, query: str, limit: int = 20) -> dict:
        username = re.sub(r"^@|^https?://(?:www\.)?t\.me/", "", query.strip().lower())
        username = username.split("/")[0]
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{3,31}", username):
            return {
                "category": "telegram",
                "status": "unsupported",
                "error": "Public Telegram search requires a direct username/channel name",
                "results": [],
            }
        try:
            async with httpx.AsyncClient(timeout=12, follow_redirects=True) as client:
                response = await client.get(f"https://t.me/s/{quote(username)}")
                if response.status_code != 200:
                    return {"category": "telegram", "status": "error", "error": f"HTTP {response.status_code}", "results": []}
                html = response.text
            title_match = re.search(r'<meta property="og:title" content="([^"]*)"', html)
            image_match = re.search(r'<meta property="og:image" content="([^"]*)"', html)
            desc_match = re.search(r'<meta property="og:description" content="([^"]*)"', html)
            title = title_match.group(1).strip() if title_match else username
            return {
                "category": "telegram",
                "status": "ok",
                "results": [{
                    "title": title,
                    "description": desc_match.group(1).strip() if desc_match else "Public Telegram channel",
                    "username": f"@{username}",
                    "url": f"https://t.me/{username}",
                    "profile_image": image_match.group(1) if image_match else None,
                    "category": "telegram",
                    "provider": "Telegram",
                }],
            }
        except httpx.HTTPError as exc:
            return {"category": "telegram", "status": "error", "error": str(exc), "results": []}
