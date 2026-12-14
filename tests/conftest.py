"""Shared fixtures."""
from __future__ import annotations

import pytest

from owj.config import Settings
from owj.engine import OwjEngine


@pytest.fixture
def demo_settings(tmp_path) -> Settings:
    return Settings(
        youtube_api_key="",
        cache_ttl_seconds=60,
        cache_dir=str(tmp_path / "cache"),
        http_timeout=5.0,
        max_per_platform=20,
        demo_mode=True,
    )


@pytest.fixture
def engine(demo_settings: Settings) -> OwjEngine:
    return OwjEngine(demo_settings)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    monkeypatch.setenv("OWJ_DEMO", "1")
