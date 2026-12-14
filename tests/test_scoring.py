from datetime import datetime, timedelta, timezone

from owj.models import Momentum, Platform, RawItem
from owj.scoring import rank, score_item


def _item(**kwargs) -> RawItem:
    now = datetime.now(timezone.utc)
    base = dict(
        platform=Platform.YOUTUBE,
        id="x",
        title="t",
        url="https://example.com",
        views=100_000,
        likes=5_000,
        comments=200,
        shares=100,
        published_at=now - timedelta(hours=12),
    )
    base.update(kwargs)
    return RawItem(**base)


def test_rising_young_fast():
    t = score_item(_item(views=2_000_000, published_at=datetime.now(timezone.utc) - timedelta(hours=6)))
    assert t.score > 40
    assert t.momentum in {Momentum.RISING, Momentum.PEAKING}
    assert t.velocity > 0


def test_old_low_velocity_is_established():
    t = score_item(
        _item(
            views=50_000,
            likes=100,
            comments=10,
            shares=5,
            published_at=datetime.now(timezone.utc) - timedelta(days=30),
        )
    )
    assert t.momentum is Momentum.ESTABLISHED


def test_rank_orders_by_score_desc():
    a = score_item(_item(id="a", views=10_000, published_at=datetime.now(timezone.utc) - timedelta(hours=2)))
    b = score_item(_item(id="b", views=5_000_000, published_at=datetime.now(timezone.utc) - timedelta(hours=4)))
    ordered = rank([a, b])
    assert ordered[0].rank == 1
    assert ordered[0].score >= ordered[1].score
