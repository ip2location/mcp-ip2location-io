"""Shared fixtures for the mcp-ip2location-io test suite."""

import pytest


@pytest.fixture(autouse=True)
def isolate_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure no real API key from the environment can leak into a test."""
    monkeypatch.delenv("IP2LOCATION_API_KEY", raising=False)
