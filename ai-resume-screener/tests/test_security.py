import tomllib
from pathlib import Path

import pytest

from screener import usage_limits
from screener.errors import ScreenerError

APP = Path(__file__).parent.parent


def test_usage_limit_per_visitor_and_reset(monkeypatch):
    monkeypatch.setattr(usage_limits, "_all", type(usage_limits._all)())
    visitor = []
    for _ in range(usage_limits.PER_VISITOR):
        usage_limits.take(visitor, now=100.0)
    with pytest.raises(ScreenerError, match="Too many"):
        usage_limits.take(visitor, now=101.0)
    usage_limits.take(visitor, now=100.0 + usage_limits.HOUR)


def test_usage_limit_for_the_whole_server(monkeypatch):
    monkeypatch.setattr(usage_limits, "_all", type(usage_limits._all)())
    for _ in range(usage_limits.PER_SERVER):
        usage_limits.take([], now=1.0)
    with pytest.raises(ScreenerError):
        usage_limits.take([], now=2.0)


def test_server_hides_tracebacks_and_limits_uploads():
    config = tomllib.loads((APP / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert config["client"]["showErrorDetails"] == "none"
    assert config["server"]["maxUploadSize"] <= 5


def test_secret_files_are_ignored_by_git():
    for ignore in (APP / ".gitignore", APP.parent / ".gitignore"):
        assert ".env" in ignore.read_text(encoding="utf-8").splitlines()
