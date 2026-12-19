"""Logica pura Waste Collection Calendar: eventi calendario e orario promemoria.

Nessuna dipendenza da Home Assistant: testabile fuori da HA.
"""

from __future__ import annotations

import datetime
from typing import Any

try:  # dentro il package HA
    from .const import TYPE_ICONS
except ImportError:  # caricamento standalone nei test
    from const import TYPE_ICONS  # type: ignore[no-redef]

MAX_EVENT_DAYS = 400


def collection_summary(types: list[str]) -> str:
    """Titolo evento: tipi raccolti, es. 'Plastica + Carta'."""
    return " + ".join(t.capitalize() for t in types)


def collection_description(types: list[str], place: str) -> str:
    """Descrizione evento con tipi rifiuto (icone) e zona/comune."""
    elenco = ", ".join(
        f"{TYPE_ICONS.get(t, '🗑️')} {t.capitalize()}" for t in types
    )
    return f"Porta fuori: {elenco} ({place})"


def event_dates(
    start: datetime.datetime,
    end: datetime.datetime,
    max_days: int = MAX_EVENT_DAYS,
) -> list[datetime.date]:
    """Date degli eventi giornalieri che intersecano [start, end).

    Un evento all-day del giorno D occupa [D 00:00, D+1 00:00): entra
    se interseca l'intervallo richiesto. In particolare con `end` a
    mezzanotte il giorno di `end` è escluso. Intervallo limitato a
    `max_days` giorni per non generare liste infinite.
    """
    if end <= start:
        return []
    dates: list[datetime.date] = []
    date = start.date()
    while len(dates) < max_days:
        day_start = datetime.datetime.combine(
            date, datetime.time.min, tzinfo=start.tzinfo
        )
        day_end = day_start + datetime.timedelta(days=1)
        if day_start >= end:
            break
        if day_end > start:
            dates.append(date)
        date += datetime.timedelta(days=1)
    return dates


def parse_notify_time(value: Any, default: str = "20:00:00") -> datetime.time:
    """Orario promemoria da config; invalido/assente = default esistente."""
    for candidate in (value, default):
        if candidate is None:
            continue
        if isinstance(candidate, datetime.time):
            return candidate
        try:
            return datetime.time.fromisoformat(str(candidate).strip())
        except ValueError:
            continue
    return datetime.time(20, 0)


def normalize_notify_time(value: Any, default: str = "20:00:00") -> str:
    """Orario promemoria salvato in forma canonica HH:MM:SS."""
    return parse_notify_time(value, default).isoformat()


def form_value(submitted: dict | None, key: str, fallback: Any) -> Any:
    """Valore da mostrare nel form: quello appena inserito vince.

    Se la validazione fallisce (es. promemoria attivo senza
    destinatari) il form va ripresentato con le scelte dell'utente,
    non con i valori salvati: altrimenti un toggle appena acceso
    torna spento e sembra che la selezione non resti.
    """
    if submitted is not None and key in submitted:
        return submitted[key]
    return fallback


def effective_option(options: dict, data: dict, key: str, default: Any) -> Any:
    """Valore effettivo: options vince anche se svuotato (''/[]/False)."""
    if key in (options or {}):
        return options[key]
    if key in (data or {}):
        return data[key]
    return default


def preserved_options(
    current: dict, defaults: dict, keys: tuple[str, ...]
) -> dict:
    """Opzioni da conservare salvando una sola sezione del form.

    Chiavi presenti in `current` restano come sono, anche svuotate
    (es. destinatari [] o pdf_url ''); le assenti prendono il default.
    """
    return {
        key: current[key] if key in current else defaults.get(key)
        for key in keys
    }


def preserved_calendar_options(current: dict, defaults: dict) -> dict:
    """Opzioni calendario da conservare cambiando solo la notifica.

    Chiavi presenti in `current` restano come sono, anche svuotate
    (es. pdf_url '' = ricerca automatica); le assenti prendono il
    default. Così l'orario promemoria si cambia senza riscaricare il
    PDF e senza perdere calendario/zona già configurati.
    """
    return {
        key: current[key] if key in current else defaults.get(key)
        for key in ("calendario", "comune", "zona", "pdf_url")
    }
