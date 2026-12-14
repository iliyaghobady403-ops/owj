"""Shared HTTP helpers with polite User-Agent and timeouts."""
from __future__ import annotations

from typing import Any

import httpx

from owj import __version__

USER_AGENT = f"Owj/{__version__} (+https://github.com/iliyaghobady403-ops/owj; creator=@qyyur)"


def client(timeout: float = 20.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        timeout=timeout,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json, text/plain, */*"},
        follow_redirects=True,
    )


async def get_json(url: str, *, params: dict[str, Any] | None = None, timeout: float = 20.0) -> Any:
    async with client(timeout) as c:
        r = await c.get(url, params=params)
        r.raise_for_status()
        return r.json()
