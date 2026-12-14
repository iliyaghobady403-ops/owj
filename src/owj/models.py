"""Core data types for Owj. Plain dataclasses, no web framework coupling."""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class Platform(str, Enum):
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    INSTAGRAM = "instagram"

    @property
    def label(self) -> str:
        return {"youtube": "YouTube", "tiktok": "TikTok", "instagram": "Instagram"}[self.value]


class Momentum(str, Enum):
    """Where a trend sits on its life cycle."""

    RISING = "rising"        # young and accelerating
    PEAKING = "peaking"      # high velocity, broad reach right now
    ESTABLISHED = "established"  # large but older / decelerating


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class RawItem:
    """A single piece of content as a provider returns it, before scoring."""

    platform: Platform
    id: str
    title: str
    url: str
    author: str = ""
    views: int = 0
    likes: int = 0
    comments: int = 0
    shares: int = 0
    published_at: datetime | None = None
    hashtags: list[str] = field(default_factory=list)
    sound: str = ""
    thumbnail: str = ""
    source: str = ""        # which endpoint/dataset the row came from
    fetched_at: datetime = field(default_factory=_utcnow)

    def age_hours(self, now: datetime | None = None) -> float:
        if self.published_at is None:
            return float("nan")
        now = now or _utcnow()
        delta = (now - self.published_at).total_seconds() / 3600.0
        return max(delta, 0.0)


@dataclass(slots=True)
class TrendItem:
    """A scored, ranked trend ready for the API, CLI or dashboard."""

    raw: RawItem
    score: float = 0.0              # 0-100 composite trend score
    velocity: float = 0.0           # views per hour
    engagement_rate: float = 0.0    # (likes + comments + shares) / views
    momentum: Momentum = Momentum.ESTABLISHED
    rank: int = 0

    def to_dict(self) -> dict[str, Any]:
        r = self.raw
        return {
            "rank": self.rank,
            "platform": r.platform.value,
            "platform_label": r.platform.label,
            "id": r.id,
            "title": r.title,
            "url": r.url,
            "author": r.author,
            "views": r.views,
            "likes": r.likes,
            "comments": r.comments,
            "shares": r.shares,
            "hashtags": r.hashtags,
            "sound": r.sound,
            "thumbnail": r.thumbnail,
            "published_at": r.published_at.isoformat() if r.published_at else None,
            "age_hours": None if r.published_at is None else round(r.age_hours(), 1),
            "source": r.source,
            "fetched_at": r.fetched_at.isoformat(),
            "score": round(self.score, 1),
            "velocity": round(self.velocity, 1),
            "engagement_rate": round(self.engagement_rate, 4),
            "momentum": self.momentum.value,
        }


@dataclass(slots=True)
class ProviderStatus:
    """Honest per-provider report: did it work, how fresh, why not."""

    platform: Platform
    ok: bool
    count: int = 0
    source: str = ""
    freshness: str = ""        # e.g. "live", "cached 8m", "sample dataset"
    note: str = ""             # human-readable reason on degrade

    def to_dict(self) -> dict[str, Any]:
        return {
            "platform": self.platform.value,
            "platform_label": self.platform.label,
            "ok": self.ok,
            "count": self.count,
            "source": self.source,
            "freshness": self.freshness,
            "note": self.note,
        }


@dataclass(slots=True)
class TrendReport:
    query: dict[str, Any]
    items: list[TrendItem]
    statuses: list[ProviderStatus]
    generated_at: datetime = field(default_factory=_utcnow)

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "generated_at": self.generated_at.isoformat(),
            "count": len(self.items),
            "providers": [s.to_dict() for s in self.statuses],
            "items": [i.to_dict() for i in self.items],
        }


@dataclass(slots=True)
class ContentIdea:
    """A concrete, do-this-next suggestion built from real trends."""

    cluster: str                   # the theme / keyword / hashtag it is built on
    platform: Platform
    format: str                    # Short, Reel, long-form, carousel...
    length_hint: str
    title_angles: list[str] = field(default_factory=list)
    hook_ideas: list[str] = field(default_factory=list)
    hashtags: list[str] = field(default_factory=list)
    sounds: list[str] = field(default_factory=list)
    why: str = ""                  # the signal that justifies the idea
    evidence_urls: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        d["platform"] = self.platform.value
        d["platform_label"] = self.platform.label
        return d
