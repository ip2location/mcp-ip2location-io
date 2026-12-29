"""Tests for the IP2Location.io MCP server.

All HTTP is mocked with respx. No live API calls and no real API key are used.
"""

from __future__ import annotations

import json
import logging

import httpx
import pytest
import respx

from ip2locationio.server import (
    IPLIO_API_BASE,
    IPLIO_BULK_API_BASE,
    MAX_IPS_PER_REQUEST,
    MCPServer,
    get_geolocation,
    mcp,
)

SAMPLE_SINGLE = {
    "ip": "8.8.8.8",
    "country_code": "US",
    "country_name": "United States of America",
    "region_name": "California",
    "city_name": "Mountain View",
    "latitude": 37.405992,
    "longitude": -122.078515,
    "zip_code": "94043",
    "time_zone": "-07:00",
    "asn": "15169",
    "as": "Google LLC",
    "is_proxy": False,
}

SAMPLE_BULK = [
    {
        "ip": "1.1.1.1",
        "country_code": "AU",
        "country_name": "Australia",
        "city_name": "Brisbane",
        "asn": "13335",
        "as": "Cloudflare, Inc.",
        "is_proxy": False,
    },
    {
        "ip": "8.8.8.8",
        "country_code": "US",
        "country_name": "United States of America",
        "city_name": "Mountain View",
        "asn": "15169",
        "as": "Google LLC",
        "is_proxy": False,
    },
]

TEST_API_KEY = "test-key-not-real"


def test_server_instantiates_with_sdk_compat_alias() -> None:
    """The module-level server is created via MCPServer (v2 name, or v1 FastMCP alias)."""
    assert isinstance(mcp, MCPServer)
    assert mcp.name == "ip2locationio"


@pytest.mark.asyncio
async def test_server_lists_get_geolocation_tool() -> None:
    tools = await mcp.list_tools()
    names = [tool.name for tool in tools]
    assert "get_geolocation" in names
    tool = next(t for t in tools if t.name == "get_geolocation")
    # SDK v1 exposes inputSchema; v2 renamed it to input_schema.
    schema = getattr(tool, "input_schema", None) or getattr(tool, "inputSchema", None)
    assert schema is not None
    assert "ip" in schema.get("properties", {})
    assert "ip" in schema.get("required", [])


@pytest.mark.asyncio
@respx.mock
async def test_single_ip_lookup_returns_expected_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("IP2LOCATION_API_KEY", TEST_API_KEY)
    route = respx.get(IPLIO_API_BASE).mock(return_value=httpx.Response(200, json=SAMPLE_SINGLE))

    result = await get_geolocation("8.8.8.8")

    assert route.called
    request = route.calls.last.request
    assert request.url.params["ip"] == "8.8.8.8"
    assert request.url.params["key"] == TEST_API_KEY
    assert isinstance(result, dict)
    assert result["ip"] == "8.8.8.8"
    assert result["country_code"] == "US"
    assert result["city_name"] == "Mountain View"
    assert result["asn"] == "15169"
    assert result["is_proxy"] is False


@pytest.mark.asyncio
@respx.mock
async def test_bulk_lookup_sends_json_payload_and_parses_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("IP2LOCATION_API_KEY", TEST_API_KEY)
    route = respx.post(IPLIO_BULK_API_BASE).mock(
        return_value=httpx.Response(200, json=SAMPLE_BULK)
    )

    result = await get_geolocation("1.1.1.1, 8.8.8.8")

    assert route.called
    request = route.calls.last.request
    assert request.url.params["format"] == "json"
    assert request.url.params["key"] == TEST_API_KEY
    assert json.loads(request.content.decode()) == ["1.1.1.1", "8.8.8.8"]
    assert result == SAMPLE_BULK


@pytest.mark.asyncio
@respx.mock
async def test_bulk_lookup_falls_back_to_individual_requests_when_bulk_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("IP2LOCATION_API_KEY", TEST_API_KEY)
    respx.post(IPLIO_BULK_API_BASE).mock(return_value=httpx.Response(500))

    def single_response(request: httpx.Request) -> httpx.Response:
        ip = request.url.params["ip"]
        payload = dict(SAMPLE_SINGLE)
        payload["ip"] = ip
        return httpx.Response(200, json=payload)

    respx.get(IPLIO_API_BASE).mock(side_effect=single_response)

    result = await get_geolocation("1.1.1.1,8.8.8.8")

    assert isinstance(result, dict)
    assert result["1.1.1.1"]["ip"] == "1.1.1.1"
    assert result["8.8.8.8"]["ip"] == "8.8.8.8"
    assert result["8.8.8.8"]["country_code"] == "US"


@pytest.mark.asyncio
@respx.mock
async def test_single_ip_http_error_returns_clear_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("IP2LOCATION_API_KEY", TEST_API_KEY)
    respx.get(IPLIO_API_BASE).mock(return_value=httpx.Response(500, text="internal error"))

    result = await get_geolocation("8.8.8.8")

    assert result == "Unable to fetch geolocation for IP 8.8.8.8."


@pytest.mark.asyncio
@respx.mock
async def test_single_ip_timeout_returns_clear_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("IP2LOCATION_API_KEY", TEST_API_KEY)
    respx.get(IPLIO_API_BASE).mock(side_effect=httpx.TimeoutException("request timed out"))

    result = await get_geolocation("8.8.8.8")

    assert result == "Unable to fetch geolocation for IP 8.8.8.8."


@pytest.mark.asyncio
@respx.mock
async def test_bulk_http_error_and_failed_fallback_returns_per_ip_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("IP2LOCATION_API_KEY", TEST_API_KEY)
    respx.post(IPLIO_BULK_API_BASE).mock(return_value=httpx.Response(503))
    respx.get(IPLIO_API_BASE).mock(side_effect=httpx.TimeoutException("request timed out"))

    result = await get_geolocation("1.1.1.1, 8.8.8.8")

    assert result == {
        "1.1.1.1": {"error": "Unable to fetch geolocation for IP 1.1.1.1."},
        "8.8.8.8": {"error": "Unable to fetch geolocation for IP 8.8.8.8."},
    }


@pytest.mark.asyncio
@respx.mock
async def test_single_ip_without_api_key_calls_api_without_key() -> None:
    """A single-IP lookup works keylessly and omits the key query param."""
    route = respx.get(IPLIO_API_BASE).mock(return_value=httpx.Response(200, json=SAMPLE_SINGLE))

    result = await get_geolocation("8.8.8.8")

    assert route.called
    request = route.calls.last.request
    assert request.url.params["ip"] == "8.8.8.8"
    assert "key" not in request.url.params
    assert result == SAMPLE_SINGLE


@pytest.mark.asyncio
@respx.mock
async def test_multi_ip_lookup_without_api_key_skips_bulk_api() -> None:
    """Without a key the Bulk API is never called; IPs are queried one by one."""
    bulk_route = respx.post(IPLIO_BULK_API_BASE).mock(
        return_value=httpx.Response(200, json=SAMPLE_BULK)
    )

    def single_response(request: httpx.Request) -> httpx.Response:
        ip = request.url.params["ip"]
        payload = dict(SAMPLE_SINGLE)
        payload["ip"] = ip
        return httpx.Response(200, json=payload)

    single_route = respx.get(IPLIO_API_BASE).mock(side_effect=single_response)

    result = await get_geolocation("1.1.1.1, 8.8.8.8")

    assert not bulk_route.called
    assert single_route.call_count == 2
    for call in single_route.calls:
        assert "key" not in call.request.url.params
    assert isinstance(result, dict)
    assert result["1.1.1.1"]["ip"] == "1.1.1.1"
    assert result["8.8.8.8"]["ip"] == "8.8.8.8"


@pytest.mark.asyncio
async def test_empty_input_returns_validation_message() -> None:
    assert await get_geolocation("") == "No valid IP addresses provided."
    assert await get_geolocation("  , \n") == "No valid IP addresses provided."


def test_httpx_info_logging_is_disabled() -> None:
    """Request URLs are not logged by httpx at INFO by default."""
    assert logging.getLogger("httpx").getEffectiveLevel() >= logging.WARNING


@pytest.mark.asyncio
@respx.mock
async def test_lookup_with_api_key_does_not_leak_key_into_logs(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Single and bulk lookups keep the key out of captured INFO logs."""
    monkeypatch.setenv("IP2LOCATION_API_KEY", TEST_API_KEY)
    caplog.set_level(logging.INFO)
    respx.get(IPLIO_API_BASE).mock(return_value=httpx.Response(200, json=SAMPLE_SINGLE))
    respx.post(IPLIO_BULK_API_BASE).mock(return_value=httpx.Response(200, json=SAMPLE_BULK))

    await get_geolocation("8.8.8.8")
    await get_geolocation("1.1.1.1, 8.8.8.8")

    assert TEST_API_KEY not in caplog.text


@pytest.mark.asyncio
@respx.mock
async def test_api_key_is_masked_in_httpx_logs(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Even with httpx INFO logging on, the filter masks the key."""
    monkeypatch.setenv("IP2LOCATION_API_KEY", TEST_API_KEY)
    caplog.set_level(logging.INFO, logger="httpx")
    respx.get(IPLIO_API_BASE).mock(return_value=httpx.Response(200, json=SAMPLE_SINGLE))
    respx.post(IPLIO_BULK_API_BASE).mock(return_value=httpx.Response(200, json=SAMPLE_BULK))

    await get_geolocation("8.8.8.8")
    await get_geolocation("1.1.1.1, 8.8.8.8")

    assert TEST_API_KEY not in caplog.text
    assert "key=***" in caplog.text


def _ip_list(count: int) -> str:
    return ",".join(f"10.0.{i // 256}.{i % 256}" for i in range(count))


@pytest.mark.asyncio
@respx.mock
async def test_over_limit_input_is_rejected_without_any_api_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """More IPs than the Bulk API accepts must not fan out into single lookups."""
    monkeypatch.setenv("IP2LOCATION_API_KEY", TEST_API_KEY)
    bulk_route = respx.post(IPLIO_BULK_API_BASE).mock(
        return_value=httpx.Response(200, json=SAMPLE_BULK)
    )
    single_route = respx.get(IPLIO_API_BASE).mock(
        return_value=httpx.Response(200, json=SAMPLE_SINGLE)
    )

    result = await get_geolocation(_ip_list(MAX_IPS_PER_REQUEST + 1))

    assert isinstance(result, str)
    assert str(MAX_IPS_PER_REQUEST) in result
    assert not bulk_route.called
    assert not single_route.called


@pytest.mark.asyncio
@respx.mock
async def test_input_at_the_limit_still_uses_the_bulk_api(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("IP2LOCATION_API_KEY", TEST_API_KEY)
    route = respx.post(IPLIO_BULK_API_BASE).mock(
        return_value=httpx.Response(200, json=SAMPLE_BULK)
    )

    result = await get_geolocation(_ip_list(MAX_IPS_PER_REQUEST))

    assert route.called
    assert len(json.loads(route.calls.last.request.content.decode())) == MAX_IPS_PER_REQUEST
    assert result == SAMPLE_BULK
