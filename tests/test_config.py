from owj.config import load_settings


def test_load_settings_youtube(monkeypatch, tmp_path):
    monkeypatch.setenv("YOUTUBE_API_KEY", "test-key")
    monkeypatch.setenv("OWJ_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("OWJ_DEMO", "0")
    s = load_settings()
    assert s.youtube_ready is True
    assert s.cache_dir == str(tmp_path)
