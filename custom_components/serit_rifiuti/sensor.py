"""Sensori Serit Rifiuti: rifiuti oggi, domani e prossima raccolta."""

from __future__ import annotations

import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DEFAULT_NAME, DOMAIN
from .coordinator import SeritRifiutiCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SeritRifiutiCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            RifiutiGiornoSensor(coordinator, entry, offset=0),
            RifiutiGiornoSensor(coordinator, entry, offset=1),
            ProssimaRaccoltaSensor(coordinator, entry),
        ]
    )


class SeritRifiutiSensorBase(CoordinatorEntity[SeritRifiutiCoordinator], SensorEntity):
    """Base comune: device info e aggiornamento a mezzanotte."""

    _attr_has_entity_name = False
    _attr_icon = "mdi:trash-can-outline"
    _suggested_object_id: str | None = None

    @property
    def suggested_object_id(self) -> str | None:
        # Entity id pulito (sensor.rifiuti_domani) senza prefisso device,
        # per compatibilita' con automazioni esistenti.
        return self._suggested_object_id

    def __init__(
        self, coordinator: SeritRifiutiCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"{DEFAULT_NAME} Zona {coordinator.zona}",
            manufacturer="Serit",
            model="Calendario raccolta rifiuti",
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()

        @callback
        def _midnight_update(_now: datetime.datetime) -> None:
            self.async_write_ha_state()

        # A mezzanotte "oggi" e "domani" cambiano anche senza refresh dati.
        self.async_on_remove(
            async_track_time_change(
                self.hass, _midnight_update, hour=0, minute=0, second=5
            )
        )


class RifiutiGiornoSensor(SeritRifiutiSensorBase):
    """Numero di tipi di rifiuto raccolti oggi (offset 0) o domani (offset 1).

    L'attributo "rifiuti" contiene la lista dei tipi (minuscoli), es.
    ["secco", "umido"]: compatibile con le automazioni di notifica che
    leggono state_attr('sensor.rifiuti_domani', 'rifiuti').
    """

    def __init__(
        self,
        coordinator: SeritRifiutiCoordinator,
        entry: ConfigEntry,
        offset: int,
    ) -> None:
        super().__init__(coordinator, entry)
        self._offset = offset
        label = "oggi" if offset == 0 else "domani"
        self._attr_name = f"Rifiuti {label}"
        self._suggested_object_id = f"rifiuti_{label}"
        self._attr_unique_id = f"{entry.entry_id}_rifiuti_{label}"
        self._attr_native_unit_of_measurement = "tipi"

    @property
    def _date(self) -> datetime.date:
        return dt_util.now().date() + datetime.timedelta(days=self._offset)

    @property
    def native_value(self) -> int:
        return len(self.coordinator.collections_on(self._date))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "rifiuti": self.coordinator.collections_on(self._date),
            "data": self._date.isoformat(),
            "zona": self.coordinator.zona,
        }


class ProssimaRaccoltaSensor(SeritRifiutiSensorBase):
    """Data della prossima raccolta, con tipi e giorni mancanti."""

    _attr_device_class = SensorDeviceClass.DATE
    _attr_icon = "mdi:calendar-clock"

    def __init__(
        self, coordinator: SeritRifiutiCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_name = "Prossima raccolta rifiuti"
        self._suggested_object_id = "prossima_raccolta_rifiuti"
        self._attr_unique_id = f"{entry.entry_id}_prossima_raccolta"

    @property
    def _next(self) -> tuple[datetime.date, list[str]] | None:
        # Da domani in poi: la raccolta di oggi avviene al mattino,
        # quindi "prossima" e' sempre la successiva a quella odierna.
        tomorrow = dt_util.now().date() + datetime.timedelta(days=1)
        return self.coordinator.next_collection(tomorrow)

    @property
    def native_value(self) -> datetime.date | None:
        nxt = self._next
        return nxt[0] if nxt else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        nxt = self._next
        if not nxt:
            return {"rifiuti": [], "zona": self.coordinator.zona}
        date, types = nxt
        return {
            "rifiuti": types,
            "giorni": (date - dt_util.now().date()).days,
            "zona": self.coordinator.zona,
        }
