"""FastAPI app: JSON API + the Owj dashboard (single-page, no build step)."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from owj import __author__, __creator_url__, __version__
from owj.config import load_settings
from owj.engine import OwjEngine
from owj.providers.tiktok import live_enabled as tiktok_live_enabled

STATIC = Path(__file__).parent / "static"

app = FastAPI(
    title="Owj",
    description="Cross-platform trend discovery for content creators. Created by @qyyur.",
    version=__version__,
    contact={"name": f"@{__author__}", "url": __creator_url__},
)


@app.get("/api/health")
async def health() -> dict:
    s = load_settings()
    return {
        "ok": True,
        "version": __version__,
        "creator": f"@{__author__}",
        "creator_url": __creator_url__,
        "youtube_ready": s.youtube_ready,
        "demo_mode": s.demo_mode,
    }


@app.get("/api/status")
async def status() -> dict:
    s = load_settings()
    return {
        "youtube": {
            "ready": s.youtube_ready,
            "note": "Set YOUTUBE_API_KEY for live YouTube Data API v3 trends." if not s.youtube_ready else "Live.",
        },
        "tiktok": {
            "ready": True,
            "live": tiktok_live_enabled(),
            "note": (
                "OWJ_TIKTOK_LIVE=1: tries Creative Center hashtags, degrades to labelled samples."
                if tiktok_live_enabled()
                else "No keyless TikTok trend API (Creative Center needs a signed login). Labelled sample dataset only."
            ),
        },
        "instagram": {
            "ready": True,
            "live": False,
            "note": "No public trend API without login. Labelled sample dataset only.",
        },
        "cache_ttl_seconds": s.cache_ttl_seconds,
        "demo_mode": s.demo_mode,
    }


@app.get("/api/trends")
async def trends(
    q: str = Query("", description="Niche / keyword"),
    region: str = Query("US"),
    category: str = Query(""),
    platforms: str = Query("all"),
    limit: int = Query(40, ge=1, le=200),
    no_cache: bool = Query(False),
) -> JSONResponse:
    engine = OwjEngine()
    report = await engine.discover(
        query=q, region=region, category=category,
        platforms=platforms, limit=limit, use_cache=not no_cache,
    )
    return JSONResponse(report.to_dict())


@app.get("/api/ideas")
async def ideas(
    q: str = Query(""),
    region: str = Query("US"),
    platforms: str = Query("all"),
    limit: int = Query(40, ge=1, le=200),
    max_ideas: int = Query(8, ge=1, le=20),
    lang: str = Query("auto"),
) -> JSONResponse:
    engine = OwjEngine()
    report, idea_list = await engine.ideas(
        query=q, region=region, platforms=platforms,
        limit=limit, max_ideas=max_ideas, language=lang,
    )
    return JSONResponse({
        "generated_at": report.generated_at.isoformat(),
        "query": report.query,
        "providers": [s.to_dict() for s in report.statuses],
        "trend_count": len(report.items),
        "ideas": [i.to_dict() for i in idea_list],
    })


@app.get("/", response_class=HTMLResponse)
async def dashboard() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/about", response_class=HTMLResponse)
async def about() -> FileResponse:
    return FileResponse(STATIC / "about.html")


if STATIC.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")
