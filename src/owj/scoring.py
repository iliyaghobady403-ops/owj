"""Trend scoring: velocity, engagement, recency → a 0-100 score + momentum label."""
from __future__ import annotations

import math
from datetime import datetime, timezone

from owj.models import Momentum, RawItem, TrendItem


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def score_item(raw: RawItem, now: datetime | None = None) -> TrendItem:
    now = now or datetime.now(timezone.utc)
    age_h = raw.age_hours(now)
    if math.isnan(age_h) or age_h <= 0:
        age_h = 24.0

    velocity = raw.views / max(age_h, 0.5)

    interactions = raw.likes + raw.comments + raw.shares
    engagement = (interactions / raw.views) if raw.views > 0 else 0.0
    engagement = _clamp(engagement, 0.0, 1.0)

    recency = math.exp(-age_h / 48.0)

    vel_norm = _clamp(math.log10(velocity + 1.0) / 6.0, 0.0, 1.0)
    eng_norm = _clamp(math.log10(engagement * 1000 + 1.0) / 3.0, 0.0, 1.0)
    reach_norm = _clamp(math.log10(raw.views + 1.0) / 7.0, 0.0, 1.0)

    score = 100.0 * (0.40 * vel_norm + 0.25 * eng_norm + 0.20 * recency + 0.15 * reach_norm)

    if age_h <= 48 and velocity >= 500:
        momentum = Momentum.RISING
    elif age_h <= 168 and velocity >= 200:
        momentum = Momentum.PEAKING
    else:
        momentum = Momentum.ESTABLISHED

    return TrendItem(
        raw=raw,
        score=score,
        velocity=velocity,
        engagement_rate=engagement,
        momentum=momentum,
    )


def rank(items: list[TrendItem]) -> list[TrendItem]:
    ordered = sorted(items, key=lambda t: t.score, reverse=True)
    for i, t in enumerate(ordered, start=1):
        t.rank = i
    return ordered
