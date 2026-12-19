"""Calendario Waste Collection Calendar: un evento per ogni giorno di raccolta."""

from __future__ import annotations

import datetime

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .events import collection_description, collection_summary, event_dates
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
    _attr_suggested_object_id = "raccolta_rifiuti"

    def __init__(
        self, coordinator: SeritRifiutiCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_calendario"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=coordinator.device_name,
            manufacturer="Waste Collection Calendar",
            model="Calendario raccolta rifiuti",
        )

    def _event_for(self, date: datetime.date) -> CalendarEvent | None:
        types = self.coordinator.collections_on(date)
        if not types:
            return None
        return CalendarEvent(
            summary=collection_summary(types),
            start=date,
            end=date + datetime.timedelta(days=1),
            description=collection_description(
                types, self.coordinator.device_name
            ),
        )

    @property
    def extra_state_attributes(self) -> dict[str, str]:
        # Endpoint ICS autenticato per scaricare/esportare il calendario.
        return {"url_export_ics": self.coordinator.ics_path}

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
        for date in event_dates(start_date, end_date):
            event = self._event_for(date)
            if event:
                events.append(event)
        return events
