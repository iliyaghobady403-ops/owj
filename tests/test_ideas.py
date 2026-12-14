from datetime import datetime, timedelta, timezone

from owj.ideas import generate_ideas
from owj.models import Momentum, Platform, RawItem, TrendItem


def _trend(title: str, tags: list[str], platform: Platform = Platform.TIKTOK) -> TrendItem:
    now = datetime.now(timezone.utc)
    raw = RawItem(
        platform=platform,
        id=title[:8],
        title=title,
        url="https://example.com/" + title[:8],
        views=500_000,
        likes=40_000,
        comments=1000,
        shares=5000,
        published_at=now - timedelta(hours=10),
        hashtags=tags,
        sound="Beat",
    )
    return TrendItem(raw=raw, score=72, velocity=50_000, engagement_rate=0.09, momentum=Momentum.RISING)


def test_ideas_persian_when_titles_persian():
    items = [
        _trend("ترفند نورپردازی ریل", ["ریلز", "نور"]),
        _trend("کپشن فارسی برای سیو", ["کپشن", "فارسی"]),
    ]
    ideas = generate_ideas(items, language="auto", max_ideas=3)
    assert ideas
    assert any("ای" in t or "ر" in t for idea in ideas for t in idea.title_angles)


def test_ideas_english():
    items = [
        _trend("Hook formulas that stop the scroll", ["hooks", "reels"], Platform.INSTAGRAM),
        _trend("CTA killing retention", ["cta", "retention"], Platform.YOUTUBE),
    ]
    ideas = generate_ideas(items, language="en", max_ideas=4)
    assert 1 <= len(ideas) <= 4
    assert all(idea.title_angles and idea.hook_ideas for idea in ideas)
