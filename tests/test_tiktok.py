import asyncio

import httpx
import pytest

from owj.providers import tiktok


def _boom(*a, **k):
    raise AssertionError("network must not be called by default")


def test_default_is_labelled_sample_without_network(monkeypatch):
    monkeypatch.delenv("OWJ_TIKTOK_LIVE", raising=False)
    monkeypatch.setattr(httpx.AsyncClient, "get", _boom)
    items, st = asyncio.run(tiktok.fetch_tiktok(region="US", limit=5))
    assert items and st.freshness == "sample dataset"
    assert st.source == "bundled-sample"
    assert "no keyless" in st.note.lower()


@pytest.mark.parametrize("payload", [{"code": 40101, "msg": "no permission", "data": {}}])
def test_live_refusal_falls_back(monkeypatch, payload):
    monkeypatch.setenv("OWJ_TIKTOK_LIVE", "1")

    async def fake_get(self, url, params=None):
        return httpx.Response(200, json=payload, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    items, st = asyncio.run(tiktok.fetch_tiktok(region="US", limit=5))
    assert items and st.freshness == "sample dataset"
    assert "40101" in st.note


def test_live_rows_are_marked_live(monkeypatch):
    monkeypatch.setenv("OWJ_TIKTOK_LIVE", "1")
    payload = {"code": 0, "data": {"list": [{"hashtag_name": "fyp", "video_count": 10}]}}

    async def fake_get(self, url, params=None):
        return httpx.Response(200, json=payload, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    items, st = asyncio.run(tiktok.fetch_tiktok(region="US", limit=5))
    assert st.freshness == "live" and items[0].title == "#fyp"
