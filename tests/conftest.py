import os

import pytest

from trello_mcp.config import reset_config

# NOTE: Cleared at import, before test modules import the server and register its tools.
os.environ.pop("TRELLO_DISABLE_DESTRUCTIVES", None)


@pytest.fixture(autouse=True)
def _trello_env(monkeypatch):
    monkeypatch.setenv("TRELLO_API_KEY", "test-key")
    monkeypatch.setenv("TRELLO_TOKEN", "test-token")
    reset_config()
    yield
    reset_config()
