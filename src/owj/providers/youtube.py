"""YouTube Data API v3 — official trending + search. Needs YOUTUBE_API_KEY."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from owj.models import Platform, ProviderStatus, RawItem
from owj.net import USER_AGENT

API = "https://www.googleapis.com/youtube/v3"


def _parse_rfc3339(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        return datetime.fromisoformat(s).astimezone(timezone.utc)
    except ValueError:
        return None


def _tags(snippet: dict[str, Any]) -> list[str]:
    tags = snippet.get("tags") or []
    return [str(t).lstrip("#") for t in tags if t][:12]


async def fetch_youtube(
    *,
    api_key: str,
    region: str = "US",
    category: str = "",
    query: str = "",
    limit: int = 40,
    timeout: float = 20.0,
) -> tuple[list[RawItem], ProviderStatus]:
    if not api_key:
        return [], ProviderStatus(
            platform=Platform.YOUTUBE,
            ok=False,
            source="youtube-data-api-v3",
            freshness="unavailable",
            note="Set YOUTUBE_API_KEY to enable live YouTube trends. See README.",
        )

    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    items: list[RawItem] = []
    source = "videos.list?chart=mostPopular"
    note = ""

    try:
        async with httpx.AsyncClient(timeout=timeout, headers=headers, follow_redirects=True) as client:
            if query.strip():
                source = "search.list + videos.list"
                sparams: dict[str, Any] = {
                    "part": "snippet",
                    "type": "video",
                    "order": "viewCount",
                    "maxResults": min(limit, 50),
                    "q": query.strip(),
                    "regionCode": region.upper()[:2],
                    "key": api_key,
                }
                if region.upper() in {"IR", "AF", "TJ"}:
                    # Prefer Persian-language results for Iran / Farsi niches.
                    sparams["relevanceLanguage"] = "fa"
                sr = await client.get(f"{API}/search", params=sparams)
                if sr.status_code == 403:
                    body = sr.json() if sr.headers.get("content-type", "").startswith("application/json") else {}
                    err = (body.get("error") or {}).get("message") or "quota or key rejected"
                    return [], ProviderStatus(
                        platform=Platform.YOUTUBE, ok=False, source=source,
                        freshness="error", note=f"YouTube API 403: {err}",
                    )
                sr.raise_for_status()
                ids = [it["id"]["videoId"] for it in sr.json().get("items", []) if it.get("id", {}).get("videoId")]
            else:
                vparams: dict[str, Any] = {
                    "part": "snippet,statistics,contentDetails",
                    "chart": "mostPopular",
                    "regionCode": region.upper()[:2],
                    "maxResults": min(limit, 50),
                    "key": api_key,
                }
                if category.strip():
                    vparams["videoCategoryId"] = category.strip()
                vr = await client.get(f"{API}/videos", params=vparams)
                if vr.status_code == 403:
                    body = vr.json() if vr.headers.get("content-type", "").startswith("application/json") else {}
                    err = (body.get("error") or {}).get("message") or "quota or key rejected"
                    return [], ProviderStatus(
                        platform=Platform.YOUTUBE, ok=False, source=source,
                        freshness="error", note=f"YouTube API 403: {err}",
                    )
                vr.raise_for_status()
                payload = vr.json()
                ids = [it["id"] for it in payload.get("items", [])]
                # We already have full details — map them now.
                for it in payload.get("items", []):
                    items.append(_map_video(it))
                status = ProviderStatus(
                    platform=Platform.YOUTUBE, ok=True, count=len(items),
                    source=source, freshness="live", note=note,
                )
                return items[:limit], status

            if not ids:
                return [], ProviderStatus(
                    platform=Platform.YOUTUBE, ok=True, count=0, source=source,
                    freshness="live", note="No videos matched the query.",
                )

            # Hydrate search results with statistics.
            for i in range(0, len(ids), 50):
                chunk = ids[i : i + 50]
                vr = await client.get(
                    f"{API}/videos",
                    params={
                        "part": "snippet,statistics,contentDetails",
                        "id": ",".join(chunk),
                        "key": api_key,
                    },
                )
                vr.raise_for_status()
                for it in vr.json().get("items", []):
                    items.append(_map_video(it))

    except httpx.HTTPError as exc:
        return [], ProviderStatus(
            platform=Platform.YOUTUBE, ok=False, source=source,
            freshness="error", note=f"HTTP error: {exc.__class__.__name__}: {exc}",
        )

    return items[:limit], ProviderStatus(
        platform=Platform.YOUTUBE, ok=True, count=len(items[:limit]),
        source=source, freshness="live", note=note,
    )


def _map_video(it: dict[str, Any]) -> RawItem:
    snippet = it.get("snippet") or {}
    stats = it.get("statistics") or {}
    vid = it.get("id") if isinstance(it.get("id"), str) else (it.get("id") or {}).get("videoId", "")
    thumbs = snippet.get("thumbnails") or {}
    thumb = (thumbs.get("medium") or thumbs.get("high") or thumbs.get("default") or {}).get("url", "")
    return RawItem(
        platform=Platform.YOUTUBE,
        id=str(vid),
        title=str(snippet.get("title") or ""),
        url=f"https://www.youtube.com/watch?v={vid}",
        author=str(snippet.get("channelTitle") or ""),
        views=int(stats.get("viewCount") or 0),
        likes=int(stats.get("likeCount") or 0),
        comments=int(stats.get("commentCount") or 0),
        shares=0,
        published_at=_parse_rfc3339(snippet.get("publishedAt")),
        hashtags=_tags(snippet),
        thumbnail=str(thumb),
        source="youtube-data-api-v3",
    )
