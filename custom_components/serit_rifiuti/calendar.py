"""Calendario Serit Rifiuti: un evento per ogni giorno di raccolta."""

from __future__ import annotations

import datetime

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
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
    async_add_entities([RaccoltaRifiutiCalendar(coordinator, entry)])


class RaccoltaRifiutiCalendar(
    CoordinatorEntity[SeritRifiutiCoordinator], CalendarEntity
):
    """Calendario con le raccolte della zona configurata."""

    _attr_has_entity_name = False
    _attr_name = "Raccolta rifiuti"

    @property
    def suggested_object_id(self) -> str:
        return "raccolta_rifiuti"

    def __init__(
        self, coordinator: SeritRifiutiCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_calendario"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"{DEFAULT_NAME} Zona {coordinator.zona}",
            manufacturer="Serit",
            model="Calendario raccolta rifiuti",
        )

    def _event_for(self, date: datetime.date) -> CalendarEvent | None:
        types = self.coordinator.collections_on(date)
        if not types:
            return None
        summary = " + ".join(t.capitalize() for t in types)
        return CalendarEvent(
            summary=summary,
            start=date,
            end=date + datetime.timedelta(days=1),
            description=f"Raccolta rifiuti Mozzecane Zona {self.coordinator.zona}",
        )

    @property
    def event(self) -> CalendarEvent | None:
        nxt = self.coordinator.next_collection(dt_util.now().date())
        if not nxt:
            return None
        return self._event_for(nxt[0])

    async def async_get_events(
        self,
        hass: HomeAssistant,
        start_date: datetime.datetime,
        end_date: datetime.datetime,
    ) -> list[CalendarEvent]:
        events: list[CalendarEvent] = []
        date = start_date.date()
        last = end_date.date()
        while date <= last:
            event = self._event_for(date)
            if event:
                events.append(event)
            date += datetime.timedelta(days=1)
        return events
