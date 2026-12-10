"""Sensor platform for Confluo."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import ConfluoCoordinator
from .entity import ConfluoEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Confluo sensors."""
    coordinator: ConfluoCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            ConfluoUnreadMessagesSensor(coordinator),
            ConfluoActiveRoomsSensor(coordinator),
            ConfluoActiveBridgesSensor(coordinator),
        ]
    )


class ConfluoUnreadMessagesSensor(ConfluoEntity, SensorEntity):
    """Total unread messages across all Confluo networks."""

    _attr_translation_key = "unread_messages"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "messages"

    def __init__(self, coordinator: ConfluoCoordinator) -> None:
        super().__init__(coordinator, "unread_messages")

    @property
    def native_value(self) -> int:
        if self.coordinator.data is None:
            return 0
        return self.coordinator.data.total_unread

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        if data is None:
            return {}
        rooms_with_unread = [
            {
                "room_id": r.room_id,
                "name": r.name,
                "network": r.network,
                "unread_count": r.unread_count,
            }
            for r in data.rooms.values()
            if not r.is_bridge_bot and r.unread_count > 0
        ]
        rooms_with_unread.sort(key=lambda item: (-item["unread_count"], item["name"]))
        return {
            "highlights": data.total_highlights,
            "by_network": data.unread_by_network,
            "rooms_with_unread": rooms_with_unread[:25],
        }


class ConfluoActiveRoomsSensor(ConfluoEntity, SensorEntity):
    """Number of active (non-bot) joined rooms."""

    _attr_translation_key = "active_rooms"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "rooms"

    def __init__(self, coordinator: ConfluoCoordinator) -> None:
        super().__init__(coordinator, "active_rooms")

    @property
    def native_value(self) -> int:
        if self.coordinator.data is None:
            return 0
        return self.coordinator.data.active_rooms_count


class ConfluoActiveBridgesSensor(ConfluoEntity, SensorEntity):
    """Number of active bridged networks detected from joined rooms."""

    _attr_translation_key = "active_bridges"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "bridges"

    def __init__(self, coordinator: ConfluoCoordinator) -> None:
        super().__init__(coordinator, "active_bridges")

    @property
    def native_value(self) -> int:
        if self.coordinator.data is None:
            return 0
        return len(self.coordinator.data.detected_bridges)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        return {"bridges": data.detected_bridges if data else []}
