import pytest
import respx
from httpx import Response

from owj.providers.youtube import fetch_youtube


@pytest.mark.asyncio
async def test_youtube_no_key():
    items, status = await fetch_youtube(api_key="")
    assert items == []
    assert status.ok is False


@pytest.mark.asyncio
@respx.mock
async def test_youtube_trending_maps_rows():
    respx.get("https://www.googleapis.com/youtube/v3/videos").mock(
        return_value=Response(
            200,
            json={
                "items": [
                    {
                        "id": "abc123",
                        "snippet": {
                            "title": "Demo Video",
                            "channelTitle": "DemoChan",
                            "publishedAt": "2026-12-13T10:00:00Z",
                            "tags": ["demo", "trend"],
                            "thumbnails": {"medium": {"url": "https://example.com/t.jpg"}},
                        },
                        "statistics": {"viewCount": "100000", "likeCount": "5000", "commentCount": "200"},
                    }
                ]
            },
        )
    )
    items, status = await fetch_youtube(api_key="fake", region="US", limit=5)
    assert status.ok
    assert len(items) == 1
    assert items[0].id == "abc123"
    assert items[0].views == 100000
    assert "demo" in items[0].hashtags
