"""Tiny disk cache with TTL. Avoids hammering APIs between dashboard refreshes."""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any


class DiskCache:
    def __init__(self, root: str, ttl_seconds: int = 900) -> None:
        self.root = Path(root)
        self.ttl = max(0, int(ttl_seconds))
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
        return self.root / f"{digest}.json"

    def get(self, key: str) -> Any | None:
        if self.ttl <= 0:
            return None
        path = self._path(key)
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if time.time() - float(payload.get("ts", 0)) > self.ttl:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
            return None
        return payload.get("data")

    def set(self, key: str, data: Any) -> None:
        path = self._path(key)
        tmp = path.with_suffix(".tmp")
        blob = json.dumps({"ts": time.time(), "data": data}, ensure_ascii=False, default=str)
        try:
            tmp.write_text(blob, encoding="utf-8")
            os.replace(tmp, path)
        except OSError:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    def clear(self) -> int:
        n = 0
        for p in self.root.glob("*.json"):
            try:
                p.unlink()
                n += 1
            except OSError:
                pass
        return n
