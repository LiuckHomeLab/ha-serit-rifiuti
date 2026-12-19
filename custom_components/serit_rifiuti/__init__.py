"""Integrazione Serit Rifiuti: calendario raccolta rifiuti da PDF Serit."""

from __future__ import annotations

import datetime
import logging
import os

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_change

from .const import (
    CONF_CALENDARIO,
    CONF_COMUNE,
    CONF_NOTIFY_ENABLED,
    CONF_NOTIFY_TARGETS,
    CONF_NOTIFY_TIME,
    CONF_NOTIFY_WHEN_EMPTY,
    CONF_PDF_URL,
    CONF_ZONA,
    DEFAULT_CALENDARIO,
    DEFAULT_COMUNE,
    DEFAULT_NOTIFY_TIME,
    DEFAULT_ZONA,
    DOMAIN,
)
from .coordinator import SeritRifiutiCoordinator
from .events import effective_option, parse_notify_time
from .notification import async_send_notification

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR, Platform.CALENDAR, Platform.BUTTON]

CARD_URL = "/serit_rifiuti/serit-rifiuti-card.js"
CARD_VERSION = "1.3.6"

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Registra la card Lovelace inclusa nell'integrazione."""
    if "frontend" in hass.config.components and "http" in hass.config.components:
        try:
            from homeassistant.components.frontend import add_extra_js_url
            from homeassistant.components.http import StaticPathConfig

            frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
            await hass.http.async_register_static_paths(
                [StaticPathConfig("/serit_rifiuti", frontend_dir, False)]
            )
            add_extra_js_url(hass, f"{CARD_URL}?v={CARD_VERSION}")
        except Exception:  # noqa: BLE001 - la card e' opzionale
            _LOGGER.exception("Registrazione card Serit Rifiuti fallita")
    return True


def _entry_option(entry: ConfigEntry, key: str, default):
    # Un campo svuotato in options (''/[]/False) resta svuotato.
    return effective_option(entry.options, entry.data, key, default)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Configura l'integrazione da una config entry."""
    calendario = _entry_option(entry, CONF_CALENDARIO, DEFAULT_CALENDARIO)
    comune = _entry_option(entry, CONF_COMUNE, DEFAULT_COMUNE)
    zona = _entry_option(entry, CONF_ZONA, DEFAULT_ZONA)
    pdf_url = _entry_option(entry, CONF_PDF_URL, None)
    coordinator = SeritRifiutiCoordinator(
        hass, calendario, comune, zona, pdf_url, entry.entry_id
    )
    await coordinator.async_load_cache()
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    # Notifica serale integrata (orario e destinatari configurabili).
    if _entry_option(entry, CONF_NOTIFY_ENABLED, False):
        targets = _entry_option(entry, CONF_NOTIFY_TARGETS, [])
        when_empty = _entry_option(entry, CONF_NOTIFY_WHEN_EMPTY, True)
        time_str = _entry_option(entry, CONF_NOTIFY_TIME, DEFAULT_NOTIFY_TIME)
        notify_time = parse_notify_time(time_str, DEFAULT_NOTIFY_TIME)
        try:
            datetime.time.fromisoformat(str(time_str))
        except ValueError:
            _LOGGER.warning(
                "Orario notifica non valido %r, uso %s", time_str, notify_time
            )

        @callback
        def _scheduled_notification(_now: datetime.datetime) -> None:
            hass.async_create_task(
                async_send_notification(hass, coordinator, targets, when_empty)
            )

        entry.async_on_unload(
            async_track_time_change(
                hass,
                _scheduled_notification,
                hour=notify_time.hour,
                minute=notify_time.minute,
                second=notify_time.second,
            )
        )
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Ricarica l'integrazione quando cambiano le opzioni."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Scarica l'integrazione."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok
