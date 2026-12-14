"""Platform providers. Each returns RawItem rows + a ProviderStatus."""
from __future__ import annotations

from owj.providers.instagram import fetch_instagram
from owj.providers.tiktok import fetch_tiktok
from owj.providers.youtube import fetch_youtube

__all__ = ["fetch_youtube", "fetch_tiktok", "fetch_instagram"]
