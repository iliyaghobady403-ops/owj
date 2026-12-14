<div align="center">

<img src="assets/logo.svg" width="88" alt="Owj logo">

# Owj

**اوج — peak.** Cross-platform trend discovery for content creators.<br>
Pull ranked signals from **YouTube**, **TikTok** and **Instagram**, score them by velocity and engagement, then turn them into concrete titles, hooks and formats.

[![CI](https://github.com/iliyaghobady403-ops/owj/actions/workflows/ci.yml/badge.svg)](https://github.com/iliyaghobady403-ops/owj/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/iliyaghobady403-ops/owj)](https://github.com/iliyaghobady403-ops/owj/releases)
[![Python](https://img.shields.io/badge/python-3.10%E2%80%933.13-3776ab)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-a78bfa)](LICENSE)
[![Telegram](https://img.shields.io/badge/creator-%40qyyur-26A5E4?logo=telegram)](https://t.me/qyyur)

**Created by [@qyyur](https://t.me/qyyur)** · [Website](https://iliyaghobady403-ops.github.io/owj/) · [Dashboard screenshot](assets/dashboard.png)

</div>

---

## What you get

| Capability | Detail |
|---|---|
| YouTube | Official Data API v3 — `chart=mostPopular` by region/category, or niche search |
| TikTok | Labelled sample set by default (no keyless TikTok trend API); opt-in Creative Center attempt with `OWJ_TIKTOK_LIVE=1` |
| Instagram | Honest labelled sample set (no public trend API without login) |
| Trend score | Views/hour + engagement + recency + reach → 0–100, with rising / peaking / established |
| Content ideas | Title angles, hooks, format, length, hashtags, sounds — Persian or English |
| Surfaces | CLI, JSON API, dark dashboard |
| Ops | Disk cache, rate-friendly timeouts, Docker, GitHub Actions CI |

Owj never asks for a platform login and never touches breach / leak data.

## Quick start

```bash
pip install "git+https://github.com/iliyaghobady403-ops/owj"
export OWJ_DEMO=1          # sample data for TikTok/IG (and YouTube if no key)
owj --version              # prints @qyyur credit
owj status
owj discover --region IR --platforms tiktok,instagram --limit 15
owj ideas --region IR --lang fa --max 5
owj serve                  # dashboard + API on :8080
```

### Live YouTube

1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create a project → enable **YouTube Data API v3**.
3. Create an API key (Application restrictions recommended).
4. Export it and scan:

```bash
export YOUTUBE_API_KEY=your_key_here
unset OWJ_DEMO
owj discover --region US --platforms youtube --limit 20
owj discover -q "content hooks" --region IR --platforms youtube,tiktok
```

Without a key, YouTube reports `needs YOUTUBE_API_KEY` and the other platforms still work.

### Docker

```bash
docker build -t owj .
docker run --rm -p 8080:8080 -e OWJ_DEMO=1 owj serve
# with a YouTube key:
docker run --rm -p 8080:8080 -e YOUTUBE_API_KEY=your_key owj serve
```

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Version + creator + YouTube readiness |
| GET | `/api/status` | Per-platform notes |
| GET | `/api/trends?q=&region=IR&platforms=all&limit=40` | Ranked trends JSON |
| GET | `/api/ideas?q=&region=IR&lang=fa&max_ideas=8` | Content ideas JSON |
| GET | `/` | Dashboard |
| GET | `/about` | About + creator credit |

## Platform honesty

- **YouTube** — live the moment `YOUTUBE_API_KEY` is set. Subject to Google quota.
- **TikTok** — there is no keyless public trend API. The Creative Center hashtag feed now answers anonymous requests with code `40101` ("no permission") and only works with a signed, logged-in session (re-checked 2026-12-15), and the Research API needs an approved academic account. So Owj serves `src/owj/data/sample_trends.json` with `freshness: sample dataset` and says so in `note`. `OWJ_TIKTOK_LIVE=1` still tries Creative Center in case TikTok reopens it, and falls back to the samples on any refusal. **Do not treat TikTok rows as live rankings unless `freshness` says `live`.**
- **Instagram** — Meta does not offer a public trend API without login. Owj ships a labelled sample set so the idea engine and UI stay usable. **Do not treat Instagram rows as live Explore rankings.**

Every response includes a `providers[]` block with `source`, `freshness` and `note`.

## Config (env)

See [`.env.example`](.env.example).

| Variable | Default | Meaning |
|---|---|---|
| `YOUTUBE_API_KEY` | empty | Enables live YouTube |
| `OWJ_DEMO` | off | Force sample/demo behaviour |
| `OWJ_TIKTOK_LIVE` | off | Try the TikTok Creative Center feed (currently refused without a signed login) |
| `OWJ_CACHE_TTL` | 900 | Disk cache seconds |
| `OWJ_CACHE_DIR` | `~/.cache/owj` | Cache path |
| `OWJ_HOST` / `OWJ_PORT` | `0.0.0.0` / `8080` | Dashboard bind |

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
ruff check .
pytest -q
```

## Creator

**[@qyyur](https://t.me/qyyur)** — keep this credit when you fork or redistribute. See [NOTICE](NOTICE).

## License

MIT
