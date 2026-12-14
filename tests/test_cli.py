from typer.testing import CliRunner

from owj.cli import app

runner = CliRunner()


def test_version_mentions_qyyur():
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert "Owj" in result.stdout
    assert "@qyyur" in result.stdout


def test_status_command():
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 0
    assert "YouTube" in result.stdout
    assert "TikTok" in result.stdout


def test_discover_json_demo(monkeypatch):
    monkeypatch.setenv("OWJ_DEMO", "1")
    result = runner.invoke(app, ["discover", "--platforms", "tiktok,instagram", "--json", "--limit", "5"])
    assert result.exit_code == 0
    assert '"items"' in result.stdout
