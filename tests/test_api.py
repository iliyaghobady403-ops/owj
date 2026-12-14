import pytest
from fastapi.testclient import TestClient

from owj.web.app import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("OWJ_DEMO", "1")
    return TestClient(app)


def test_health(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["creator"] == "@qyyur"


def test_trends_demo(client: TestClient):
    r = client.get("/api/trends", params={"platforms": "tiktok,instagram", "region": "IR", "limit": 10})
    assert r.status_code == 200
    body = r.json()
    assert body["count"] >= 1
    assert "items" in body
    assert "providers" in body


def test_ideas_demo(client: TestClient):
    r = client.get("/api/ideas", params={"platforms": "tiktok,instagram", "lang": "fa", "max_ideas": 3})
    assert r.status_code == 200
    body = r.json()
    assert body["ideas"]
    assert body["ideas"][0]["title_angles"]


def test_dashboard_html(client: TestClient):
    r = client.get("/")
    assert r.status_code == 200
    assert "Owj" in r.text
    assert "@qyyur" in r.text


def test_about_html(client: TestClient):
    r = client.get("/about")
    assert r.status_code == 200
    assert "@qyyur" in r.text
