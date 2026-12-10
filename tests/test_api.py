"""Tests for the Confluo Matrix API client and network detection."""

from __future__ import annotations

import re

import aiohttp
from aioresponses import aioresponses
import pytest

from custom_components.confluo.api import (
    ConfluoAuthError,
    ConfluoClient,
    ConfluoConnectionError,
    detect_network,
)

BASE = "https://matrix.example.com"


def test_detect_network_bridge_ghosts_and_bots() -> None:
    own = "@alice:example.com"
    assert detect_network({own, "@whatsapp_39123:example.com"}, own) == ("whatsapp", False)
    assert detect_network({own, "@whatsappbot:example.com"}, own) == ("whatsapp", True)
    assert detect_network({own, "@telegram_42:example.com"}, own) == ("telegram", False)
    assert detect_network({own, "@claudebot:example.com"}, own) == ("ai", False)
    assert detect_network({own, "@bob:example.com"}, own) == ("matrix", False)


async def test_server_versions_and_sliding_sync() -> None:
    async with aiohttp.ClientSession() as session:
        client = ConfluoClient(session, BASE)
        with aioresponses() as mocked:
            mocked.get(
                f"{BASE}/_matrix/client/versions",
                payload={
                    "versions": ["v1.11", "v1.12"],
                    "unstable_features": {"org.matrix.simplified_msc3575": True},
                },
            )
            res = await client.async_server_versions()
            assert res.sliding_sync_supported is True
            assert "v1.12" in res.versions


async def test_login_and_whoami() -> None:
    async with aiohttp.ClientSession() as session:
        client = ConfluoClient(session, BASE)
        with aioresponses() as mocked:
            mocked.post(
                f"{BASE}/_matrix/client/v3/login",
                payload={
                    "user_id": "@alice:example.com",
                    "access_token": "syt_secret",
                    "device_id": "DEV1",
                },
            )
            mocked.get(
                f"{BASE}/_matrix/client/v3/account/whoami",
                payload={"user_id": "@alice:example.com"},
            )
            login = await client.async_login("alice", "pw")
            assert login.user_id == "@alice:example.com"
            assert client.access_token == "syt_secret"
            assert await client.async_whoami() == "@alice:example.com"


async def test_auth_and_connection_errors() -> None:
    async with aiohttp.ClientSession() as session:
        client = ConfluoClient(session, BASE, access_token="bad_token")
        with aioresponses() as mocked:
            mocked.get(
                f"{BASE}/_matrix/client/v3/account/whoami",
                status=401,
                payload={"errcode": "M_UNKNOWN_TOKEN", "error": "Invalid token"},
            )
            with pytest.raises(ConfluoAuthError):
                await client.async_whoami()

        with aioresponses() as mocked:
            mocked.get(
                f"{BASE}/_matrix/client/versions",
                exception=aiohttp.ClientConnectionError("refused"),
            )
            with pytest.raises(ConfluoConnectionError):
                await client.async_server_versions()


async def test_send_message() -> None:
    async with aiohttp.ClientSession() as session:
        client = ConfluoClient(session, BASE, access_token="syt_tok")
        with aioresponses() as mocked:
            mocked.put(
                re.compile(
                    r"^https://matrix\.example\.com/_matrix/client/v3/rooms/(!abc:example\.com|%21abc%3Aexample\.com)/send/m\.room\.message/"
                ),
                payload={"event_id": "$ev1"},
            )
            event_id = await client.async_send_message(
                "!abc:example.com",
                "Hello!",
                formatted_body="<b>Hello!</b>",
            )
            assert event_id == "$ev1"
