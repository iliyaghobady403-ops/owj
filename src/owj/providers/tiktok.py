"""TikTok trend rows.

TikTok has no keyless public trend API. The Creative Center hashtag feed that
used to answer anonymous requests now returns code 40101 ("no permission")
unless the request carries a signed, logged-in session header (re-checked
2026-12-15). Owj therefore serves the bundled, clearly labelled sample set by
default and does not pretend it is live. Set OWJ_TIKTOK_LIVE=1 to try the
Creative Center feed anyway (for example if TikTok reopens it); any failure
still falls back to the labelled samples.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from importlib import resources
from typing import Any

import httpx

from owj.models import Platform, ProviderStatus, RawItem
from owj.net import USER_AGENT

# Creative Center hashtags feed (country-aware). Unofficial; opt-in only.
CREATIVE_CENTER = (
    "https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pad/v1/"
)


def _load_samples() -> list[dict[str, Any]]:
    data = resources.files("owj").joinpath("data/sample_trends.json").read_text(encoding="utf-8")
    blob = json.loads(data)
    return list(blob.get("tiktok") or [])


SAMPLE_NOTE = (
    "Sample data: TikTok offers no keyless trend API (Creative Center now requires "
    "a signed login). Rows come from the bundled sample set, not live TikTok."
)


def live_enabled() -> bool:
    return os.environ.get("OWJ_TIKTOK_LIVE", "").strip().lower() in {"1", "true", "yes", "on"}


def _sample_items(region: str, query: str, limit: int) -> list[RawItem]:
    now = datetime.now(timezone.utc)
    out: list[RawItem] = []
    q = query.strip().lower()
    for row in _load_samples():
        tags = [str(t).lstrip("#") for t in (row.get("hashtags") or [])]
        title = str(row.get("title") or "")
        if q and q not in title.lower() and q not in " ".join(tags).lower() and q not in str(row.get("sound") or "").lower():
            continue
        age_h = float(row.get("age_hours") or 24)
        out.append(
            RawItem(
                platform=Platform.TIKTOK,
                id=str(row["id"]),
                title=title,
                url=str(row.get("url") or f"https://www.tiktok.com/@/video/{row['id']}"),
                author=str(row.get("author") or ""),
                views=int(row.get("views") or 0),
                likes=int(row.get("likes") or 0),
                comments=int(row.get("comments") or 0),
                shares=int(row.get("shares") or 0),
                published_at=now - timedelta(hours=age_h),
                hashtags=tags,
                sound=str(row.get("sound") or ""),
                thumbnail=str(row.get("thumbnail") or ""),
                source="bundled-sample",
            )
        )
        if len(out) >= limit:
            break
    return out


async def fetch_tiktok(
    *,
    region: str = "US",
    query: str = "",
    limit: int = 40,
    timeout: float = 20.0,
    force_sample: bool = False,
) -> tuple[list[RawItem], ProviderStatus]:
    if force_sample:
        items = _sample_items(region, query, limit)
        return items, ProviderStatus(
            platform=Platform.TIKTOK, ok=True, count=len(items),
            source="bundled-sample", freshness="sample dataset",
            note="Demo mode: using the bundled TikTok sample set.",
        )

    if not live_enabled():
        items = _sample_items(region, query, limit)
        return items, ProviderStatus(
            platform=Platform.TIKTOK, ok=True, count=len(items),
            source="bundled-sample", freshness="sample dataset",
            note=SAMPLE_NOTE,
        )

    # Attempt a public Creative Center hashtag pull; map hashtags into synthetic
    # trend rows (Creative Center returns hashtags, not full videos).
    country = region.upper()[:2]
    params = {
        "period": "7",
        "page": "1",
        "limit": str(min(limit, 50)),
        "country_code": country,
    }
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Referer": "https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en",
    }
    try:
        async with httpx.AsyncClient(timeout=timeout, headers=headers, follow_redirects=True) as client:
            r = await client.get(CREATIVE_CENTER, params=params)
            if r.status_code != 200:
                raise httpx.HTTPStatusError(f"status {r.status_code}", request=r.request, response=r)
            try:
                payload = r.json()
            except ValueError:
                raise ValueError("Creative Center answered with a web page, not JSON") from None
            code = payload.get("code")
            if code not in (None, 0, "0"):
                raise PermissionError(f"Creative Center code {code}: {payload.get('msg') or 'refused'}")
            # Creative Center shapes vary; look for a list under common keys.
            rows = (
                (payload.get("data") or {}).get("list")
                or (payload.get("data") or {}).get("hashtag_list")
                or payload.get("list")
                or []
            )
            if not isinstance(rows, list) or not rows:
                raise ValueError("empty Creative Center payload")

            now = datetime.now(timezone.utc)
            items: list[RawItem] = []
            q = query.strip().lower()
            for row in rows:
                name = str(row.get("hashtag_name") or row.get("name") or row.get("title") or "").lstrip("#")
                if not name:
                    continue
                if q and q not in name.lower():
                    continue
                # Creative Center exposes video counts / publish counts, not true view totals.
                video_count = int(row.get("video_count") or row.get("publish_cnt") or row.get("video_views") or 0)
                # Approximate a "trend row" so scoring still works.
                views = max(video_count * 800, video_count)  # rough public-signal proxy
                items.append(
                    RawItem(
                        platform=Platform.TIKTOK,
                        id=f"cc-{name}",
                        title=f"#{name}",
                        url=f"https://www.tiktok.com/tag/{name}",
                        author="TikTok Creative Center",
                        views=views,
                        likes=0,
                        comments=0,
                        shares=0,
                        published_at=now - timedelta(hours=12),
                        hashtags=[name],
                        sound="",
                        thumbnail="",
                        source="tiktok-creative-center",
                    )
                )
                if len(items) >= limit:
                    break

            if items:
                return items, ProviderStatus(
                    platform=Platform.TIKTOK, ok=True, count=len(items),
                    source="tiktok-creative-center", freshness="live",
                    note="Hashtag trends from TikTok Creative Center (public). Not full video metadata.",
                )
    except Exception as exc:  # noqa: BLE001 — degrade path is intentional
        items = _sample_items(region, query, limit)
        return items, ProviderStatus(
            platform=Platform.TIKTOK, ok=True, count=len(items),
            source="bundled-sample", freshness="sample dataset",
            note=f"Live Creative Center unavailable ({exc}); using bundled samples.",
        )

    items = _sample_items(region, query, limit)
    return items, ProviderStatus(
        platform=Platform.TIKTOK, ok=True, count=len(items),
        source="bundled-sample", freshness="sample dataset",
        note="No live rows returned; using bundled samples.",
    )
