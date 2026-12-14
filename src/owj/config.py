"""Runtime config from environment variables. No secrets in code."""
from __future__ import annotations

import os
from dataclasses import dataclass


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


@dataclass(frozen=True, slots=True)
class Settings:
    youtube_api_key: str = ""
    cache_ttl_seconds: int = 900
    cache_dir: str = ""
    http_timeout: float = 20.0
    max_per_platform: int = 40
    host: str = "0.0.0.0"
    port: int = 8080
    demo_mode: bool = False

    @property
    def youtube_ready(self) -> bool:
        return bool(self.youtube_api_key.strip())


def load_settings() -> Settings:
    cache_dir = os.environ.get("OWJ_CACHE_DIR", "").strip()
    if not cache_dir:
        cache_dir = os.path.join(os.path.expanduser("~"), ".cache", "owj")
    demo = os.environ.get("OWJ_DEMO", "").strip().lower() in {"1", "true", "yes", "on"}
    return Settings(
        youtube_api_key=os.environ.get("YOUTUBE_API_KEY", "").strip(),
        cache_ttl_seconds=_env_int("OWJ_CACHE_TTL", 900),
        cache_dir=cache_dir,
        http_timeout=_env_float("OWJ_HTTP_TIMEOUT", 20.0),
        max_per_platform=_env_int("OWJ_MAX_PER_PLATFORM", 40),
        host=os.environ.get("OWJ_HOST", "0.0.0.0").strip() or "0.0.0.0",
        port=_env_int("OWJ_PORT", 8080),
        demo_mode=demo,
    )
