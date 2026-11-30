import pytest

from app.services.search_engine import detect_categories


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("python youtube tutorial", "youtube"),
        ("nature wallpaper", "images"),
        ("uzbek qo'shiq", "music"),
        ("telegram kanal", "telegram"),
        ("naruto anime", "anime"),
        ("oppenheimer movie", "movies"),
    ],
)
def test_category_detection(query, expected):
    assert expected in detect_categories(query)


@pytest.mark.asyncio
async def test_music_search_handles_real_provider():
    from app.services.music_search import search
    result = await search("Daft Punk", 1, 3)
    assert result["category"] == "music"
    assert result["status"] in {"ok", "error"}
