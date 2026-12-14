#!/usr/bin/env python3
"""Generate docs/demo artifacts and a CLI SVG for the README."""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["OWJ_DEMO"] = "1"

from owj.engine import OwjEngine


async def main() -> None:
    engine = OwjEngine()
    report, ideas = await engine.ideas(
        query="", region="IR", platforms="tiktok,instagram",
        limit=30, max_ideas=6, language="fa",
    )
    out = ROOT / "docs" / "demo"
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(
        json.dumps({"trends": report.to_dict(), "ideas": [i.to_dict() for i in ideas]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("wrote", out / "report.json", "items=", len(report.items), "ideas=", len(ideas))


if __name__ == "__main__":
    asyncio.run(main())
