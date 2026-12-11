"""Config flow per Serit Rifiuti."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util

from .const import (
    CONF_NOTIFY_ENABLED,
    CONF_NOTIFY_TARGETS,
    CONF_NOTIFY_TIME,
    CONF_NOTIFY_WHEN_EMPTY,
    CONF_PDF_URL,
    CONF_ZONA,
    DEFAULT_NOTIFY_TIME,
    DOMAIN,
    ZONA_A,
    ZONA_B,
)
from .coordinator import SeritRifiutiCoordinator
from .parser import parse_pdf, year_from_url

_LOGGER = logging.getLogger(__name__)

ZONA_OPTIONS = [
    selector.SelectOptionDict(value=ZONA_A, label="Zona A (Mozzecane e Quistello)"),
    selector.SelectOptionDict(
        value=ZONA_B,
        label="Zona B (San Zeno, Tormine, Grezzano, zona industriale)",
    ),
]


def _zona_schema(zona: str = ZONA_A, pdf_url: str = "") -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_ZONA, default=zona): selector.SelectSelector(
                selector.SelectSelectorConfig(options=ZONA_OPTIONS)
            ),
            vol.Optional(CONF_PDF_URL, default=pdf_url): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.URL)
            ),
        }
    )


def _notify_schema(
    enabled: bool = True,
    time: str = DEFAULT_NOTIFY_TIME,
    targets: list[str] | None = None,
    when_empty: bool = True,
) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_NOTIFY_ENABLED, default=enabled): (
                selector.BooleanSelector()
            ),
            vol.Required(CONF_NOTIFY_TIME, default=time): selector.TimeSelector(),
            vol.Optional(CONF_NOTIFY_TARGETS, default=targets or []): (
                selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="notify", multiple=True)
                )
            ),
            vol.Required(CONF_NOTIFY_WHEN_EMPTY, default=when_empty): (
                selector.BooleanSelector()
            ),
        }
    )


def _notify_error(user_input: dict[str, Any]) -> str | None:
    if user_input.get(CONF_NOTIFY_ENABLED) and not user_input.get(
        CONF_NOTIFY_TARGETS
    ):
        return "notify_targets_required"
    return None


async def _async_validate(
    hass: HomeAssistant, zona: str, pdf_url: str
) -> str | None:
    """Scarica e parsa il PDF per verificare la configurazione.

    Restituisce una chiave di errore o None se tutto ok.
    """
    coordinator = SeritRifiutiCoordinator(hass, zona, pdf_url or None)
    try:
        url = pdf_url or await coordinator._async_discover_pdf_url()
        session = async_get_clientsession(hass)
        async with session.get(url) as response:
            response.raise_for_status()
            pdf_bytes = await response.read()
    except Exception:  # noqa: BLE001
        _LOGGER.exception("Download del PDF Serit fallito")
        return "cannot_connect"
    try:
        year = year_from_url(url) or dt_util.now().year
        await hass.async_add_executor_job(parse_pdf, pdf_bytes, year)
    except Exception:  # noqa: BLE001
        _LOGGER.exception("Parsing del PDF Serit fallito")
        return "invalid_pdf"
    return None


class SeritRifiutiConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow: zona, poi notifica serale."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            zona = user_input[CONF_ZONA]
            pdf_url = (user_input.get(CONF_PDF_URL) or "").strip()
            await self.async_set_unique_id(f"mozzecane_zona_{zona.lower()}")
            self._abort_if_unique_id_configured()
            error = await _async_validate(self.hass, zona, pdf_url)
            if error is None:
                self._data = {CONF_ZONA: zona, CONF_PDF_URL: pdf_url}
                return await self.async_step_notify()
            errors["base"] = error
        return self.async_show_form(
            step_id="user", data_schema=_zona_schema(), errors=errors
        )

    async def async_step_notify(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            error = _notify_error(user_input)
            if error is None:
                self._data.update(
                    {
                        CONF_NOTIFY_ENABLED: user_input[CONF_NOTIFY_ENABLED],
                        CONF_NOTIFY_TIME: str(user_input[CONF_NOTIFY_TIME]),
                        CONF_NOTIFY_TARGETS: user_input.get(
                            CONF_NOTIFY_TARGETS, []
                        ),
                        CONF_NOTIFY_WHEN_EMPTY: user_input[
                            CONF_NOTIFY_WHEN_EMPTY
                        ],
                    }
                )
                return self.async_create_entry(
                    title=f"Raccolta rifiuti Mozzecane Zona {self._data[CONF_ZONA]}",
                    data=self._data,
                )
            errors["base"] = error
        return self.async_show_form(
            step_id="notify", data_schema=_notify_schema(), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        return SeritRifiutiOptionsFlow(config_entry)


class SeritRifiutiOptionsFlow(config_entries.OptionsFlow):
    """Options flow: zona, URL PDF e notifica serale."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._entry = config_entry

    def _current(self, key: str, default: Any) -> Any:
        return self._entry.options.get(key, self._entry.data.get(key, default))

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            zona = user_input[CONF_ZONA]
            pdf_url = (user_input.get(CONF_PDF_URL) or "").strip()
            error = _notify_error(user_input) or await _async_validate(
                self.hass, zona, pdf_url
            )
            if error is None:
                return self.async_create_entry(
                    title="",
                    data={
                        CONF_ZONA: zona,
                        CONF_PDF_URL: pdf_url,
                        CONF_NOTIFY_ENABLED: user_input[CONF_NOTIFY_ENABLED],
                        CONF_NOTIFY_TIME: str(user_input[CONF_NOTIFY_TIME]),
                        CONF_NOTIFY_TARGETS: user_input.get(
                            CONF_NOTIFY_TARGETS, []
                        ),
                        CONF_NOTIFY_WHEN_EMPTY: user_input[
                            CONF_NOTIFY_WHEN_EMPTY
                        ],
                    },
                )
            errors["base"] = error
        schema = vol.Schema(
            {
                **_zona_schema(
                    self._current(CONF_ZONA, ZONA_A),
                    self._current(CONF_PDF_URL, ""),
                ).schema,
                **_notify_schema(
                    self._current(CONF_NOTIFY_ENABLED, False),
                    self._current(CONF_NOTIFY_TIME, DEFAULT_NOTIFY_TIME),
                    self._current(CONF_NOTIFY_TARGETS, []),
                    self._current(CONF_NOTIFY_WHEN_EMPTY, True),
                ).schema,
            }
        )
        return self.async_show_form(
            step_id="init", data_schema=schema, errors=errors
        )
