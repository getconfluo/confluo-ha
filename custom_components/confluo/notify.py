"""Notify platform for Confluo."""

from __future__ import annotations

from homeassistant.components.notify import NotifyEntity, NotifyEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import ConfluoApiError
from .const import DOMAIN
from .coordinator import ConfluoCoordinator
from .entity import ConfluoEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Confluo notify entity."""
    coordinator: ConfluoCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([ConfluoNotifyEntity(coordinator)])


class ConfluoNotifyEntity(ConfluoEntity, NotifyEntity):
    """Send notifications to the default Confluo room via Home Assistant notify."""

    _attr_translation_key = "notify"
    _attr_supported_features = NotifyEntityFeature.TITLE

    def __init__(self, coordinator: ConfluoCoordinator) -> None:
        super().__init__(coordinator, "notify")

    def _resolve_default_room_id(self) -> str:
        target = self.coordinator.default_room
        if not target:
            raise ServiceValidationError(
                "No default room is configured in Confluo options. "
                "Set a default room in integration options or use confluo.send_message."
            )
        if target.startswith("!"):
            return target
        data = self.coordinator.data
        if data is None:
            raise HomeAssistantError("Confluo room list has not synced yet.")
        lower = target.lower()
        matches = [r.room_id for r in data.rooms.values() if r.name.strip().lower() == lower]
        if not matches:
            raise ServiceValidationError(f"Default Confluo room '{target}' was not found.")
        if len(matches) > 1:
            raise ServiceValidationError(
                f"Multiple Confluo rooms matched default room '{target}'; "
                "use a room_id (e.g. !abc:domain) in options."
            )
        return matches[0]

    async def async_send_message(self, message: str, title: str | None = None) -> None:
        """Send a notification message to the default Confluo room."""
        room_id = self._resolve_default_room_id()
        body = f"{title}\n{message}" if title else message
        try:
            await self.coordinator.client.async_send_message(room_id, body)
        except ConfluoApiError as err:
            raise HomeAssistantError(f"Failed to send Confluo notification: {err}") from err
