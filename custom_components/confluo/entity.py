"""Base entity for the Confluo integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_HOMESERVER_URL, CONF_USER_ID, DOMAIN
from .coordinator import ConfluoCoordinator


class ConfluoEntity(CoordinatorEntity[ConfluoCoordinator]):
    """Shared base class for Confluo entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ConfluoCoordinator, key: str) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        user_id = entry.data.get(CONF_USER_ID, "")
        homeserver = entry.data.get(CONF_HOMESERVER_URL, "")
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Confluo ({user_id})" if user_id else "Confluo",
            manufacturer="Confluo",
            model="Matrix Backend",
            configuration_url=homeserver or None,
            entry_type=DeviceEntryType.SERVICE,
        )
