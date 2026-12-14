from owj.cache import DiskCache


def test_cache_roundtrip(tmp_path):
    c = DiskCache(str(tmp_path), ttl_seconds=60)
    assert c.get("k") is None
    c.set("k", {"a": 1})
    assert c.get("k") == {"a": 1}


def test_cache_expiry(tmp_path):
    c = DiskCache(str(tmp_path), ttl_seconds=0)
    c.set("k", {"a": 1})
    # ttl 0 disables reads
    assert c.get("k") is None
