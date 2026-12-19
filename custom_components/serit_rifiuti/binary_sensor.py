"""Binary sensor Waste Collection Calendar: bidone confermato fuori."""

from __future__ import annotations

import datetime
from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .confirmation import STATUS_FUORI
from .const import DOMAIN
from .coordinator import SeritRifiutiCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SeritRifiutiCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([BidoneFuoriBinarySensor(coordinator, entry)])


class BidoneFuoriBinarySensor(
    CoordinatorEntity[SeritRifiutiCoordinator], BinarySensorEntity
):
    """Acceso quando il bidone della raccolta corrente è confermato fuori."""

    _attr_has_entity_name = False
    _attr_name = "Bidone fuori"
    _attr_icon = "mdi:trash-can"
    _attr_suggested_object_id = "bidone_fuori"

    def __init__(
        self, coordinator: SeritRifiutiCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_bidone_fuori"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=coordinator.device_name,
            manufacturer="Waste Collection Calendar",
            model="Calendario raccolta rifiuti",
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        @callback
        def _midnight_update(_now: datetime.datetime) -> None:
            self.async_write_ha_state()

        self.async_on_remove(
            async_track_time_change(
                self.hass, _midnight_update, hour=0, minute=0, second=5
            )
        )

    @property
    def is_on(self) -> bool:
        return self.coordinator.bin_state()["stato"] == STATUS_FUORI

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        state = self.coordinator.bin_state()
        date = state["data"]
        return {
            "data_raccolta": date.isoformat() if date else None,
            "rifiuti": state["rifiuti"],
            "azione_richiesta": state["azione"],
        }
