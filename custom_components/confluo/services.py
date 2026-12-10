"""Services (actions) for the Confluo integration."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
import voluptuous as vol

from .api import ConfluoApiError, RoomSummary
from .const import (
    ATTR_CONFIG_ENTRY_ID,
    ATTR_FORMATTED_MESSAGE,
    ATTR_INCLUDE_BOTS,
    ATTR_MESSAGE,
    ATTR_MSGTYPE,
    ATTR_NETWORK,
    ATTR_ONLY_UNREAD,
    ATTR_ROOM_ID,
    ATTR_ROOM_NAME,
    DOMAIN,
    SERVICE_LIST_ROOMS,
    SERVICE_SEND_MESSAGE,
)
from .coordinator import ConfluoCoordinator

SEND_MESSAGE_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_ROOM_ID): str,
        vol.Optional(ATTR_ROOM_NAME): str,
        vol.Optional(ATTR_NETWORK): str,
        vol.Required(ATTR_MESSAGE): str,
        vol.Optional(ATTR_FORMATTED_MESSAGE): str,
        vol.Optional(ATTR_MSGTYPE, default="m.text"): vol.In(["m.text", "m.notice"]),
        vol.Optional(ATTR_CONFIG_ENTRY_ID): str,
    }
)

LIST_ROOMS_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_NETWORK): str,
        vol.Optional(ATTR_ONLY_UNREAD, default=False): bool,
        vol.Optional(ATTR_INCLUDE_BOTS, default=False): bool,
        vol.Optional(ATTR_CONFIG_ENTRY_ID): str,
    }
)


def _select_coordinator(
    hass: HomeAssistant,
    config_entry_id: str | None,
) -> ConfluoCoordinator:
    coordinators: dict[str, ConfluoCoordinator] = hass.data.get(DOMAIN) or {}
    if not coordinators:
        raise ServiceValidationError("No Confluo backend is configured.")
    if config_entry_id:
        if config_entry_id not in coordinators:
            raise ServiceValidationError(f"Unknown Confluo config entry: {config_entry_id}")
        return coordinators[config_entry_id]
    if len(coordinators) > 1:
        raise ServiceValidationError(
            "Multiple Confluo accounts are configured; specify config_entry_id."
        )
    return next(iter(coordinators.values()))


def _resolve_room_id(
    coordinator: ConfluoCoordinator,
    *,
    room_id: str | None,
    room_name: str | None,
    network: str | None,
) -> str:
    if room_id:
        return room_id
    if not room_name:
        raise ServiceValidationError("Provide either room_id or room_name.")

    data = coordinator.data
    if data is None:
        raise HomeAssistantError("Confluo room list has not synced yet.")

    target = room_name.strip().lower()
    net_filter = network.strip().lower() if network else None

    matches: list[RoomSummary] = [
        room
        for room in data.rooms.values()
        if room.name.strip().lower() == target
        and (net_filter is None or room.network.lower() == net_filter)
    ]
    if not matches:
        raise ServiceValidationError(
            f"No Confluo room matched name '{room_name}'"
            + (f" on network '{network}'" if network else "")
            + "."
        )
    if len(matches) > 1:
        raise ServiceValidationError(
            f"Multiple Confluo rooms matched '{room_name}'; "
            "pass room_id or network to disambiguate."
        )
    return matches[0].room_id


def async_register_services(hass: HomeAssistant) -> None:
    """Register Confluo domain services once."""
    if hass.services.has_service(DOMAIN, SERVICE_SEND_MESSAGE):
        return

    async def handle_send_message(call: ServiceCall) -> ServiceResponse:
        coordinator = _select_coordinator(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        target_room_id = _resolve_room_id(
            coordinator,
            room_id=call.data.get(ATTR_ROOM_ID),
            room_name=call.data.get(ATTR_ROOM_NAME),
            network=call.data.get(ATTR_NETWORK),
        )
        try:
            event_id = await coordinator.client.async_send_message(
                target_room_id,
                call.data[ATTR_MESSAGE],
                msgtype=call.data[ATTR_MSGTYPE],
                formatted_body=call.data.get(ATTR_FORMATTED_MESSAGE),
            )
        except ConfluoApiError as err:
            raise HomeAssistantError(f"Failed to send Confluo message: {err}") from err

        return {
            "room_id": target_room_id,
            "event_id": event_id,
        }

    async def handle_list_rooms(call: ServiceCall) -> ServiceResponse:
        coordinator = _select_coordinator(hass, call.data.get(ATTR_CONFIG_ENTRY_ID))
        data = coordinator.data
        if data is None:
            return {"rooms": []}

        net_filter = call.data.get(ATTR_NETWORK)
        net_lower = net_filter.strip().lower() if net_filter else None
        only_unread = bool(call.data.get(ATTR_ONLY_UNREAD, False))
        include_bots = bool(call.data.get(ATTR_INCLUDE_BOTS, False))

        items: list[dict[str, Any]] = []
        for room in data.rooms.values():
            if not include_bots and room.is_bridge_bot:
                continue
            if net_lower and room.network.lower() != net_lower:
                continue
            if only_unread and room.unread_count <= 0:
                continue
            items.append(
                {
                    "room_id": room.room_id,
                    "name": room.name,
                    "network": room.network,
                    "is_bridge_bot": room.is_bridge_bot,
                    "unread_count": room.unread_count,
                    "highlight_count": room.highlight_count,
                }
            )
        items.sort(key=lambda r: (-r["unread_count"], r["name"].lower()))
        return {"rooms": items}

    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_MESSAGE,
        handle_send_message,
        schema=SEND_MESSAGE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_LIST_ROOMS,
        handle_list_rooms,
        schema=LIST_ROOMS_SCHEMA,
        supports_response=SupportsResponse.ONLY,
    )


def async_unregister_services(hass: HomeAssistant) -> None:
    """Remove Confluo domain services when the last config entry is unloaded."""
    if hass.services.has_service(DOMAIN, SERVICE_SEND_MESSAGE):
        hass.services.async_remove(DOMAIN, SERVICE_SEND_MESSAGE)
    if hass.services.has_service(DOMAIN, SERVICE_LIST_ROOMS):
        hass.services.async_remove(DOMAIN, SERVICE_LIST_ROOMS)
