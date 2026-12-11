"""Coordinator: scarica il PDF Serit, lo parsa e tiene i dati aggiornati."""

from __future__ import annotations

import datetime
import logging
import re
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import CALENDARI_URL, COMUNE_LINK_HINT, DOMAIN, TYPE_MAP
from .parser import parse_pdf, year_from_url

_LOGGER = logging.getLogger(__name__)

UPDATE_INTERVAL = datetime.timedelta(hours=12)
STORAGE_VERSION = 1


class SeritRifiutiCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Scarica e parsa il calendario PDF, con cache su disco.

    I dati sono un dict {data_iso: {"A": [tipi], "B": [tipi]}} che
    accumula gli anni parsati: a cavallo d'anno, quando Serit pubblica
    il nuovo PDF, i giorni residui dell'anno vecchio restano disponibili.
    """

    def __init__(
        self, hass: HomeAssistant, zona: str, pdf_url: str | None
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.zona = zona
        self.pdf_url = pdf_url or None
        self.source_url: str | None = None
        self._store: Store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.cache")
        self._cache: dict[str, Any] | None = None

    async def async_load_cache(self) -> None:
        """Carica la cache da disco (se presente) prima del primo refresh."""
        stored = await self._store.async_load()
        if stored and stored.get("days"):
            self._cache = stored
            self.source_url = stored.get("source_url")
            self.data = stored

    async def _async_discover_pdf_url(self) -> str:
        """Trova il link al PDF del comune sulla pagina calendari Serit."""
        session = async_get_clientsession(self.hass)
        async with session.get(CALENDARI_URL) as response:
            response.raise_for_status()
            html = await response.text()
        hrefs = re.findall(r'href=["\']([^"\']+\.pdf)["\']', html, re.IGNORECASE)
        candidates = [h for h in hrefs if COMUNE_LINK_HINT in h.lower()]
        if not candidates:
            raise UpdateFailed(
                f"Nessun PDF per '{COMUNE_LINK_HINT}' trovato su {CALENDARI_URL}"
            )
        # Se ci sono piu' anni, prendi il piu' recente.
        candidates.sort(key=lambda h: year_from_url(h) or 0)
        return candidates[-1]

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            url = self.pdf_url or await self._async_discover_pdf_url()
            session = async_get_clientsession(self.hass)
            async with session.get(url) as response:
                response.raise_for_status()
                pdf_bytes = await response.read()
            year = year_from_url(url) or dt_util.now().year
            days = await self.hass.async_add_executor_job(
                parse_pdf, pdf_bytes, year
            )
        except Exception as err:  # noqa: BLE001 - fallback alla cache
            if self._cache:
                _LOGGER.warning(
                    "Aggiornamento calendario rifiuti fallito (%s), uso la cache",
                    err,
                )
                return self._cache
            raise UpdateFailed(f"Impossibile leggere il calendario Serit: {err}") from err

        merged: dict[str, Any] = {}
        if self._cache:
            merged.update(self._cache.get("days", {}))
        merged.update(days)
        # Tieni solo l'anno corrente e il prossimo.
        current_year = dt_util.now().year
        merged = {
            day: value
            for day, value in merged.items()
            if int(day[:4]) >= current_year - 1
        }
        data = {"days": merged, "source_url": url, "year": year}
        self._cache = data
        self.source_url = url
        await self._store.async_save(data)
        return data

    def collections_on(self, date: datetime.date) -> list[str]:
        """Tipi di rifiuto raccolti nella zona configurata in una data.

        Nomi minuscoli (secco, umido, carta, plastica, verde...);
        "plastica e lattine" e' esposto come sola "plastica".
        """
        if not self.data:
            return []
        raw = self.data.get("days", {}).get(date.isoformat(), {}).get(self.zona, [])
        types: list[str] = []
        for item in raw:
            mapped = TYPE_MAP.get(item, item.lower())
            if mapped == "lattine" and "plastica" in types:
                continue
            if mapped not in types:
                types.append(mapped)
        return types

    def next_collection(
        self, from_date: datetime.date
    ) -> tuple[datetime.date, list[str]] | None:
        """Prossima data con raccolta (da from_date inclusa) e i suoi tipi."""
        if not self.data:
            return None
        for offset in range(0, 370):
            date = from_date + datetime.timedelta(days=offset)
            types = self.collections_on(date)
            if types:
                return date, types
        return None
