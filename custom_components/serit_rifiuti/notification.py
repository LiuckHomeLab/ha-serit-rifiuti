"""Notifica serale integrata: avvisa cosa portare fuori per domani."""

from __future__ import annotations

import datetime
import logging

from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import build_notification
from .coordinator import SeritRifiutiCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_send_notification(
    hass: HomeAssistant,
    coordinator: SeritRifiutiCoordinator,
    targets: list[str],
    when_empty: bool,
    force: bool = False,
) -> bool:
    """Invia la notifica per la raccolta di domani ai destinatari scelti.

    Restituisce True se la notifica e' stata inviata. Con force=True
    (pulsante di prova) invia anche se domani non c'e' raccolta e
    when_empty e' disattivato.
    """
    if not targets:
        _LOGGER.debug("Notifica rifiuti: nessun destinatario configurato")
        return False
    tomorrow = dt_util.now().date() + datetime.timedelta(days=1)
    types = coordinator.collections_on(tomorrow)
    if not types and not when_empty and not force:
        _LOGGER.debug("Notifica rifiuti: domani nessun ritiro, salto")
        return False
    title, message = build_notification(types)
    await hass.services.async_call(
        "notify",
        "send_message",
        {"title": title, "message": message},
        target={"entity_id": targets},
        blocking=True,
    )
    _LOGGER.debug("Notifica rifiuti inviata a %s: %s", targets, message)
    return True
