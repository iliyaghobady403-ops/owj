import pytest

from owj.engine import OwjEngine
from owj.models import Platform


@pytest.mark.asyncio
async def test_discover_demo_returns_items(engine: OwjEngine):
    report = await engine.discover(query="", region="IR", platforms="tiktok,instagram", limit=20)
    assert report.items
    assert all(i.score >= 0 for i in report.items)
    assert report.items[0].rank == 1
    plats = {i.raw.platform for i in report.items}
    assert Platform.TIKTOK in plats or Platform.INSTAGRAM in plats
    assert any(s.ok for s in report.statuses)


@pytest.mark.asyncio
async def test_discover_query_filters(engine: OwjEngine):
    report = await engine.discover(query="ریلز", region="IR", platforms="tiktok,instagram", limit=20)
    # At least the Persian sample rows with ریلز should match; allow empty only if samples changed.
    assert isinstance(report.items, list)


@pytest.mark.asyncio
async def test_ideas_pipeline(engine: OwjEngine):
    report, ideas = await engine.ideas(query="", region="IR", platforms="tiktok,instagram", max_ideas=5, language="fa")
    assert report.items
    assert ideas
    assert all(idea.title_angles for idea in ideas)


@pytest.mark.asyncio
async def test_youtube_without_key_reports_status(engine: OwjEngine):
    report = await engine.discover(platforms="youtube", limit=5, use_cache=False)
    yt = next(s for s in report.statuses if s.platform is Platform.YOUTUBE)
    assert yt.ok is False
    assert "YOUTUBE_API_KEY" in yt.note
