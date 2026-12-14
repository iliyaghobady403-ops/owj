#!/usr/bin/env python3
"""Generate docs/demo artifacts for the README and Pages site."""
from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("OWJ_DEMO", "1")


async def _run() -> None:
    from owj.engine import OwjEngine  # noqa: E402 — path bootstrap above

    engine = OwjEngine()
    report, ideas = await engine.ideas(
        query="",
        region="IR",
        platforms="tiktok,instagram",
        limit=30,
        max_ideas=6,
        language="fa",
    )
    out = ROOT / "docs" / "demo"
    out.mkdir(parents=True, exist_ok=True)
    payload = {"trends": report.to_dict(), "ideas": [i.to_dict() for i in ideas]}
    (out / "report.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", out / "report.json", "items=", len(report.items), "ideas=", len(ideas))


def main() -> None:
    asyncio.run(_run())


if __name__ == "__main__":
    main()
