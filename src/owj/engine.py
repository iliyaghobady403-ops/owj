"""Owj engine: fan-out to providers, score, rank, cache."""
from __future__ import annotations

import asyncio
import json
from collections.abc import Iterable
from typing import Any

from owj.cache import DiskCache
from owj.config import Settings, load_settings
from owj.ideas import generate_ideas
from owj.models import ContentIdea, Platform, ProviderStatus, RawItem, TrendItem, TrendReport
from owj.providers import fetch_instagram, fetch_tiktok, fetch_youtube
from owj.scoring import rank, score_item


def _parse_platforms(raw: str | Iterable[str] | None) -> list[Platform]:
    if raw is None or raw == "" or raw == "all":
        return [Platform.YOUTUBE, Platform.TIKTOK, Platform.INSTAGRAM]
    if isinstance(raw, str):
        parts = [p.strip().lower() for p in raw.replace(";", ",").split(",") if p.strip()]
    else:
        parts = [str(p).strip().lower() for p in raw if str(p).strip()]
    out: list[Platform] = []
    for p in parts:
        try:
            out.append(Platform(p))
        except ValueError:
            continue
    return out or [Platform.YOUTUBE, Platform.TIKTOK, Platform.INSTAGRAM]


class OwjEngine:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or load_settings()
        self.cache = DiskCache(self.settings.cache_dir, self.settings.cache_ttl_seconds)

    def _cache_key(self, **kwargs: Any) -> str:
        return "trends:" + json.dumps(kwargs, sort_keys=True, ensure_ascii=False)

    async def discover(
        self,
        *,
        query: str = "",
        region: str = "US",
        category: str = "",
        platforms: str | Iterable[str] | None = "all",
        limit: int = 50,
        use_cache: bool = True,
    ) -> TrendReport:
        plats = _parse_platforms(platforms)
        limit = max(1, min(int(limit), 200))
        per = min(self.settings.max_per_platform, limit)

        cache_key = self._cache_key(
            q=query, r=region.upper(), c=category, p=[p.value for p in plats],
            lim=limit, demo=self.settings.demo_mode, yt=bool(self.settings.youtube_api_key),
        )
        if use_cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                return _report_from_dict(cached)

        tasks = []
        order: list[Platform] = []
        for p in plats:
            order.append(p)
            if p is Platform.YOUTUBE:
                tasks.append(
                    fetch_youtube(
                        api_key="" if self.settings.demo_mode else self.settings.youtube_api_key,
                        region=region,
                        category=category,
                        query=query,
                        limit=per,
                        timeout=self.settings.http_timeout,
                    )
                )
            elif p is Platform.TIKTOK:
                tasks.append(
                    fetch_tiktok(
                        region=region,
                        query=query,
                        limit=per,
                        timeout=self.settings.http_timeout,
                        force_sample=self.settings.demo_mode,
                    )
                )
            elif p is Platform.INSTAGRAM:
                tasks.append(
                    fetch_instagram(
                        region=region,
                        query=query,
                        limit=per,
                        timeout=self.settings.http_timeout,
                    )
                )

        results = await asyncio.gather(*tasks, return_exceptions=True)

        raws: list[RawItem] = []
        statuses: list[ProviderStatus] = []
        for p, result in zip(order, results, strict=False):
            if isinstance(result, BaseException):
                statuses.append(
                    ProviderStatus(
                        platform=p, ok=False, source="engine",
                        freshness="error", note=f"{result.__class__.__name__}: {result}",
                    )
                )
                continue
            items, status = result
            raws.extend(items)
            statuses.append(status)

        scored = [score_item(r) for r in raws]
        ranked = rank(scored)[:limit]

        report = TrendReport(
            query={
                "query": query,
                "region": region.upper(),
                "category": category,
                "platforms": [p.value for p in plats],
                "limit": limit,
            },
            items=ranked,
            statuses=statuses,
        )
        if use_cache:
            self.cache.set(cache_key, report.to_dict())
        return report

    async def ideas(
        self,
        *,
        query: str = "",
        region: str = "US",
        category: str = "",
        platforms: str | Iterable[str] | None = "all",
        limit: int = 50,
        max_ideas: int = 8,
        language: str = "auto",
    ) -> tuple[TrendReport, list[ContentIdea]]:
        report = await self.discover(
            query=query, region=region, category=category,
            platforms=platforms, limit=limit,
        )
        ideas = generate_ideas(report.items, query=query, language=language, max_ideas=max_ideas)
        return report, ideas


def _report_from_dict(d: dict[str, Any]) -> TrendReport:
    """Rebuild a TrendReport from a cached dict (best-effort)."""
    from datetime import datetime

    from owj.models import Momentum, RawItem, TrendItem

    items: list[TrendItem] = []
    for row in d.get("items") or []:
        pub = row.get("published_at")
        published = datetime.fromisoformat(pub) if pub else None
        fetched = datetime.fromisoformat(row["fetched_at"]) if row.get("fetched_at") else None
        raw = RawItem(
            platform=Platform(row["platform"]),
            id=row["id"],
            title=row.get("title") or "",
            url=row.get("url") or "",
            author=row.get("author") or "",
            views=int(row.get("views") or 0),
            likes=int(row.get("likes") or 0),
            comments=int(row.get("comments") or 0),
            shares=int(row.get("shares") or 0),
            published_at=published,
            hashtags=list(row.get("hashtags") or []),
            sound=row.get("sound") or "",
            thumbnail=row.get("thumbnail") or "",
            source=row.get("source") or "",
            fetched_at=fetched or datetime.now(),
        )
        items.append(
            TrendItem(
                raw=raw,
                score=float(row.get("score") or 0),
                velocity=float(row.get("velocity") or 0),
                engagement_rate=float(row.get("engagement_rate") or 0),
                momentum=Momentum(row.get("momentum") or "established"),
                rank=int(row.get("rank") or 0),
            )
        )
    statuses = [
        ProviderStatus(
            platform=Platform(s["platform"]),
            ok=bool(s.get("ok")),
            count=int(s.get("count") or 0),
            source=s.get("source") or "",
            freshness=s.get("freshness") or "",
            note=s.get("note") or "",
        )
        for s in (d.get("providers") or [])
    ]
    gen = d.get("generated_at")
    report = TrendReport(query=dict(d.get("query") or {}), items=items, statuses=statuses)
    if gen:
        report.generated_at = datetime.fromisoformat(gen)
    return report
