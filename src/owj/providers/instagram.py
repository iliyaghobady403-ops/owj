"""Instagram public trend signals.

Instagram has no official public trend API. Without a login we can only ship
honest, labelled sample/hashtag signals. The README documents this limitation.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from importlib import resources
from typing import Any

from owj.models import Platform, ProviderStatus, RawItem


def _load_samples() -> list[dict[str, Any]]:
    data = resources.files("owj").joinpath("data/sample_trends.json").read_text(encoding="utf-8")
    blob = json.loads(data)
    return list(blob.get("instagram") or [])


async def fetch_instagram(
    *,
    region: str = "US",
    query: str = "",
    limit: int = 40,
    timeout: float = 20.0,  # kept for signature parity; unused (no live fetch)
) -> tuple[list[RawItem], ProviderStatus]:
    _ = (region, timeout)
    now = datetime.now(timezone.utc)
    q = query.strip().lower()
    items: list[RawItem] = []
    for row in _load_samples():
        tags = [str(t).lstrip("#") for t in (row.get("hashtags") or [])]
        title = str(row.get("title") or "")
        if q and q not in title.lower() and q not in " ".join(tags).lower():
            continue
        age_h = float(row.get("age_hours") or 24)
        items.append(
            RawItem(
                platform=Platform.INSTAGRAM,
                id=str(row["id"]),
                title=title,
                url=str(row.get("url") or f"https://www.instagram.com/reel/{row['id']}/"),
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
        if len(items) >= limit:
            break

    return items, ProviderStatus(
        platform=Platform.INSTAGRAM,
        ok=True,
        count=len(items),
        source="bundled-sample",
        freshness="sample dataset",
        note=(
            "Instagram has no public trend API without login. "
            "Owj ships a labelled sample set so the dashboard and idea engine stay usable. "
            "Do not treat these rows as live Explore rankings."
        ),
    )
