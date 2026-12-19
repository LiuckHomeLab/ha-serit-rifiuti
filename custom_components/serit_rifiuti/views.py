"""Endpoint HTTP autenticato per l'export ICS del calendario raccolte.

GET /api/serit_rifiuti/<entry_id>/calendario.ics
GET /api/serit_rifiuti/calendario.ics   (solo con una configurazione)

Richiede l'autenticazione Home Assistant (token o sessione): il file
non viene scritto in www/, dove sarebbe pubblico senza login. Per
questo i calendari esterni che accettano solo URL pubblici senza
credenziali non possono abbonarsi direttamente: si scarica l'ICS da
browser loggato e lo si importa, oppure si usa il servizio
serit_rifiuti.esporta_calendario_ics.

Parametri opzionali: giorni_passati (0-365, default 30),
giorni_futuri (1-730, default 400).
"""

from __future__ import annotations

import logging

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


def _int_param(request: web.Request, name: str, default: int,
               minimum: int, maximum: int) -> int | None:
    raw = request.query.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        return None
    return max(minimum, min(maximum, value))


class CalendarioIcsView(HomeAssistantView):
    """Scarica l'ICS delle raccolte di una configurazione."""

    url = f"/api/{DOMAIN}/{{entry_id}}/calendario.ics"
    name = f"api:{DOMAIN}:calendario_ics"
    requires_auth = True

    async def get(
        self, request: web.Request, entry_id: str
    ) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        coordinator = hass.data.get(DOMAIN, {}).get(entry_id)
        if coordinator is None:
            return web.json_response(
                {"error": "configurazione_non_trovata"}, status=404
            )
        return _ics_response(hass, coordinator, request)


class CalendarioIcsDefaultView(HomeAssistantView):
    """Come sopra, senza entry_id: solo se c'e' una configurazione."""

    url = f"/api/{DOMAIN}/calendario.ics"
    name = f"api:{DOMAIN}:calendario_ics_default"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        coordinators = list(hass.data.get(DOMAIN, {}).values())
        if not coordinators:
            return web.json_response(
                {"error": "nessuna_configurazione"}, status=404
            )
        if len(coordinators) > 1:
            return web.json_response(
                {
                    "error": "piu_configurazioni",
                    "message": (
                        "Usa /api/serit_rifiuti/<entry_id>/calendario.ics "
                        "(il percorso esatto e' nell'attributo "
                        "url_export_ics del calendario)."
                    ),
                },
                status=400,
            )
        return _ics_response(hass, coordinators[0], request)


def _ics_response(hass, coordinator, request: web.Request) -> web.Response:
    past = _int_param(request, "giorni_passati", 30, 0, 365)
    future = _int_param(request, "giorni_futuri", 400, 1, 730)
    if past is None or future is None:
        return web.json_response(
            {"error": "parametri_non_validi"}, status=400
        )
    text, filename, _events = coordinator.ics_export(
        hass.config.time_zone, past_days=past, future_days=future
    )
    return web.Response(
        text=text,
        content_type="text/calendar",
        charset="utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "private, max-age=3600",
        },
    )


def async_register_views(hass: HomeAssistant) -> None:
    """Registra le viste una sola volta."""
    if hass.data.get(f"{DOMAIN}_views_registered"):
        return
    hass.data[f"{DOMAIN}_views_registered"] = True
    hass.http.register_view(CalendarioIcsView())
    hass.http.register_view(CalendarioIcsDefaultView())
