"""Pulsante per inviare subito la notifica rifiuti (prova)."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_NOTIFY_TARGETS,
    CONF_NOTIFY_WHEN_EMPTY,
    DOMAIN,
)
from .coordinator import SeritRifiutiCoordinator
from .events import effective_option
from .notification import async_send_notification


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SeritRifiutiCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([InviaNotificaButton(coordinator, entry)])


class InviaNotificaButton(
    CoordinatorEntity[SeritRifiutiCoordinator], ButtonEntity
):
    """Invia ora la notifica per la raccolta di domani."""

    _attr_has_entity_name = False
    _attr_name = "Invia notifica rifiuti"
    _attr_icon = "mdi:bell-ring-outline"
    _attr_suggested_object_id = "rifiuti_invia_notifica"

    def __init__(
        self, coordinator: SeritRifiutiCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_invia_notifica"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=coordinator.device_name,
            manufacturer="Serit",
            model="Calendario raccolta rifiuti",
        )

    async def async_press(self) -> None:
        targets = effective_option(
            self._entry.options, self._entry.data, CONF_NOTIFY_TARGETS, []
        )
        when_empty = effective_option(
            self._entry.options, self._entry.data, CONF_NOTIFY_WHEN_EMPTY, True
        )
        await async_send_notification(
            self.hass, self.coordinator, targets, when_empty, force=True
        )
