"""End-to-end tests for Confluo entities, events, and services."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.core import Event, HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.confluo.api import IncomingMessage, ServerVersions, SyncResult
from custom_components.confluo.const import (
    ATTR_MESSAGE,
    ATTR_NETWORK,
    ATTR_ONLY_UNREAD,
    ATTR_ROOM_NAME,
    CONF_ACCESS_TOKEN,
    CONF_HOMESERVER_URL,
    CONF_USER_ID,
    CONF_VERIFY_SSL,
    DOMAIN,
    EVENT_MESSAGE_RECEIVED,
    SERVICE_LIST_ROOMS,
    SERVICE_SEND_MESSAGE,
)


def _initial_sync() -> SyncResult:
    return SyncResult(
        next_batch="s1",
        left_rooms=[],
        messages=[],
        room_updates={
            "!wa1:example.com": {
                "state": {
                    "events": [
                        {"type": "m.room.name", "content": {"name": "Family Group"}},
                        {
                            "type": "m.room.member",
                            "state_key": "@alice:example.com",
                            "content": {"membership": "join"},
                        },
                        {
                            "type": "m.room.member",
                            "state_key": "@whatsapp_39111:example.com",
                            "content": {"membership": "join"},
                        },
                    ]
                },
                "unread_notifications": {"notification_count": 3, "highlight_count": 1},
                "timeline": {"events": []},
            },
            "!bot1:example.com": {
                "state": {
                    "events": [
                        {"type": "m.room.name", "content": {"name": "WhatsApp Bridge Bot"}},
                        {
                            "type": "m.room.member",
                            "state_key": "@alice:example.com",
                            "content": {"membership": "join"},
                        },
                        {
                            "type": "m.room.member",
                            "state_key": "@whatsappbot:example.com",
                            "content": {"membership": "join"},
                        },
                    ]
                },
                "unread_notifications": {"notification_count": 9, "highlight_count": 0},
                "timeline": {"events": []},
            },
            "!tg1:example.com": {
                "state": {
                    "events": [
                        {"type": "m.room.name", "content": {"name": "Dev Chat"}},
                        {
                            "type": "m.room.member",
                            "state_key": "@alice:example.com",
                            "content": {"membership": "join"},
                        },
                        {
                            "type": "m.room.member",
                            "state_key": "@telegram_99:example.com",
                            "content": {"membership": "join"},
                        },
                    ]
                },
                "unread_notifications": {"notification_count": 0, "highlight_count": 0},
                "timeline": {"events": []},
            },
        },
    )


async def test_setup_entities_services_and_events(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id="@alice:example.com",
        title="Confluo (@alice:example.com)",
        data={
            CONF_HOMESERVER_URL: "https://matrix.example.com",
            CONF_USER_ID: "@alice:example.com",
            CONF_ACCESS_TOKEN: "syt_tok",
            CONF_VERIFY_SSL: True,
        },
    )
    entry.add_to_hass(hass)

    send_mock = AsyncMock(return_value="$sent123")
    second_sync = SyncResult(
        next_batch="s2",
        left_rooms=[],
        room_updates={
            "!wa1:example.com": {
                "unread_notifications": {"notification_count": 4, "highlight_count": 1},
                "timeline": {
                    "events": [
                        {
                            "type": "m.room.message",
                            "event_id": "$msg42",
                            "sender": "@whatsapp_39111:example.com",
                            "origin_server_ts": 1700000000000,
                            "content": {"msgtype": "m.text", "body": "On my way home"},
                        }
                    ]
                },
            }
        },
        messages=[
            IncomingMessage(
                room_id="!wa1:example.com",
                event_id="$msg42",
                sender="@whatsapp_39111:example.com",
                body="On my way home",
                msgtype="m.text",
                origin_server_ts=1700000000000,
            )
        ],
    )

    with (
        patch(
            "custom_components.confluo.api.ConfluoClient.async_server_versions",
            return_value=ServerVersions(versions=["v1.12"], sliding_sync_supported=True),
        ),
        patch(
            "custom_components.confluo.api.ConfluoClient.async_sync",
            side_effect=[_initial_sync(), second_sync],
        ),
        patch(
            "custom_components.confluo.api.ConfluoClient.async_send_message",
            send_mock,
        ),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        # Check sensors: bridge bot unread (9) must be excluded from total unread (3).
        unread_state = hass.states.get("sensor.confluo_alice_example_com_unread_messages")
        assert unread_state is not None
        assert unread_state.state == "3"
        assert unread_state.attributes["by_network"] == {"whatsapp": 3}

        rooms_state = hass.states.get("sensor.confluo_alice_example_com_active_rooms")
        assert rooms_state is not None
        assert rooms_state.state == "2"

        bridges_state = hass.states.get("sensor.confluo_alice_example_com_active_bridges")
        assert bridges_state is not None
        assert bridges_state.state == "2"
        assert bridges_state.attributes["bridges"] == ["telegram", "whatsapp"]

        conn_state = hass.states.get("binary_sensor.confluo_alice_example_com_backend_connected")
        assert conn_state is not None
        assert conn_state.state == "on"
        assert conn_state.attributes["sliding_sync_supported"] is True

        # Service: confluo.send_message by room_name + network.
        resp = await hass.services.async_call(
            DOMAIN,
            SERVICE_SEND_MESSAGE,
            {
                ATTR_ROOM_NAME: "Family Group",
                ATTR_NETWORK: "whatsapp",
                ATTR_MESSAGE: "Dinner is ready!",
            },
            blocking=True,
            return_response=True,
        )
        assert resp == {"room_id": "!wa1:example.com", "event_id": "$sent123"}
        send_mock.assert_awaited_once_with(
            "!wa1:example.com",
            "Dinner is ready!",
            msgtype="m.text",
            formatted_body=None,
        )

        # Service: confluo.list_rooms with filters.
        listed = await hass.services.async_call(
            DOMAIN,
            SERVICE_LIST_ROOMS,
            {ATTR_NETWORK: "whatsapp", ATTR_ONLY_UNREAD: True},
            blocking=True,
            return_response=True,
        )
        assert listed == {
            "rooms": [
                {
                    "room_id": "!wa1:example.com",
                    "name": "Family Group",
                    "network": "whatsapp",
                    "is_bridge_bot": False,
                    "unread_count": 3,
                    "highlight_count": 1,
                }
            ]
        }

        # Second sync fires confluo_message_received event.
        received: list[Event] = []
        hass.bus.async_listen(EVENT_MESSAGE_RECEIVED, received.append)

        coordinator = hass.data[DOMAIN][entry.entry_id]
        await coordinator.async_refresh()
        await hass.async_block_till_done()

        assert len(received) == 1
        assert received[0].data["room_id"] == "!wa1:example.com"
        assert received[0].data["network"] == "whatsapp"
        assert received[0].data["body"] == "On my way home"

        # Unload cleanly removes services.
        assert await hass.config_entries.async_unload(entry.entry_id)
        await hass.async_block_till_done()
        assert not hass.services.has_service(DOMAIN, SERVICE_SEND_MESSAGE)
