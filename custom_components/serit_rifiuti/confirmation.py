"""Conferma bidone fuori/rientrato: logica pura, testabile fuori da HA.

Lo stato e' per raccolta (data del ritiro) e persistito dal coordinator
in uno Store dedicato. Stati:

- ``da_confermare``: il bidone va portato fuori (sera prima / mattina);
- ``fuori``: confermato fuori, va riportato dentro dopo il ritiro;
- ``rientrato``: ciclo concluso;
- ``nessuna_raccolta``: nessuna raccolta nella finestra attiva
  (oggi/domani, piu' i giorni di grazia per il rientro).

Reset automatico: una raccolta passata mai confermata si azzera il
giorno dopo; un bidone confermato fuori ma mai rientrato resta da
rientrare per ``reset_days`` giorni dopo il ritiro, poi si azzera da
solo (cosi' un rientro dimenticato non blocca i cicli successivi).
"""

from __future__ import annotations

import copy
import datetime
from collections.abc import Mapping
from typing import Any

try:  # dentro il package HA
    from .const import DEFAULT_BIN_TYPES, TYPE_ICONS
except ImportError:  # caricamento standalone nei test
    from const import DEFAULT_BIN_TYPES, TYPE_ICONS  # type: ignore[no-redef]

STATUS_DA_CONFERMARE = "da_confermare"
STATUS_FUORI = "fuori"
STATUS_RIENTRATO = "rientrato"
STATUS_NESSUNA = "nessuna_raccolta"

AZIONE_PORTA_FUORI = "porta_fuori"
AZIONE_RIPORTA_DENTRO = "riporta_dentro"
AZIONE_NESSUNA = "nessuna"

DEFAULT_RESET_DAYS = 2
HISTORY_DAYS = 30

# Finestra di recupero la mattina del ritiro: se il promemoria serale
# non e' partito (HA spento), avvisa una volta in questa fascia.
MORNING_CATCHUP_START = datetime.time(5, 0)
MORNING_CATCHUP_END = datetime.time(13, 0)

_WEEKDAYS_IT = (
    "lunedì",
    "martedì",
    "mercoledì",
    "giovedì",
    "venerdì",
    "sabato",
    "domenica",
)

Records = dict[str, dict[str, Any]]
Collections = Mapping[datetime.date, list[str]]


def normalize_bin_types(bin_types: Any) -> list[str]:
    """Tipi con bidone da configurazione; None = default sensato.

    Una lista vuota salvata resta vuota (nessuna conferma richiesta);
    valori sconosciuti/duplicati vengono scartati.
    """
    if bin_types is None:
        return list(DEFAULT_BIN_TYPES)
    result: list[str] = []
    for item in bin_types or []:
        value = str(item).strip().lower()
        if value and value not in result:
            result.append(value)
    return result


def bin_types_on(
    collections: Collections, date: datetime.date, bin_types: Any
) -> list[str]:
    """Sottoinsieme dei tipi raccolti quel giorno che richiede il bidone."""
    allowed = set(normalize_bin_types(bin_types))
    return [t for t in collections.get(date, []) if t in allowed]


def _has_bin(collections: Collections, date: datetime.date, bin_types: Any) -> bool:
    return bool(bin_types_on(collections, date, bin_types))


def status_of(records: Records, date: datetime.date) -> str:
    record = records.get(date.isoformat()) or {}
    status = record.get("stato")
    if status in (STATUS_FUORI, STATUS_RIENTRATO):
        return status
    return STATUS_DA_CONFERMARE


def _next_collection(
    collections: Collections, from_date: datetime.date
) -> tuple[datetime.date, list[str]] | None:
    for date in sorted(collections):
        if date >= from_date and collections[date]:
            return date, list(collections[date])
    return None


def relevant_state(
    records: Records,
    collections: Collections,
    today: datetime.date,
    reset_days: int = DEFAULT_RESET_DAYS,
    bin_types: Any = None,
) -> dict[str, Any]:
    """Stato corrente del bidone e azione richiesta.

    Priorita': rientro in ritardo (raccolta passata ancora fuori),
    raccolta di oggi non conclusa, raccolta di domani, raccolta di
    oggi gia' rientrata, altrimenti nessuna raccolta attiva.
    """
    tomorrow = today + datetime.timedelta(days=1)
    nxt = _next_collection(collections, tomorrow)
    result: dict[str, Any] = {
        "stato": STATUS_NESSUNA,
        "data": None,
        "rifiuti": [],
        "rifiuti_bidone": [],
        "tipi_bidone": normalize_bin_types(bin_types),
        "azione": AZIONE_NESSUNA,
        "prossima_data": nxt[0] if nxt else None,
        "prossima_rifiuti": nxt[1] if nxt else [],
        "prossima_rifiuti_bidone": (
            bin_types_on(collections, nxt[0], bin_types) if nxt else []
        ),
    }

    def fill(date: datetime.date) -> dict[str, Any]:
        status = status_of(records, date)
        result.update(
            stato=status,
            data=date,
            rifiuti=list(collections.get(date, [])),
            rifiuti_bidone=bin_types_on(collections, date, bin_types),
            azione=(
                AZIONE_RIPORTA_DENTRO
                if status == STATUS_FUORI
                else AZIONE_PORTA_FUORI
                if status == STATUS_DA_CONFERMARE
                else AZIONE_NESSUNA
            ),
        )
        return result

    # 1) Rientro in ritardo: fuori da una raccolta passata, entro grazia.
    for offset in range(reset_days, 0, -1):
        date = today - datetime.timedelta(days=offset)
        if _has_bin(collections, date, bin_types) and status_of(records, date) == STATUS_FUORI:
            return fill(date)
    # 2) Raccolta di oggi con bidone non conclusa.
    if _has_bin(collections, today, bin_types) and status_of(records, today) != STATUS_RIENTRATO:
        return fill(today)
    # 3) Raccolta di domani con bidone (da portare fuori stasera).
    if _has_bin(collections, tomorrow, bin_types):
        return fill(tomorrow)
    # 4) Raccolta di oggi con bidone gia' rientrata: ciclo concluso.
    if _has_bin(collections, today, bin_types):
        return fill(today)
    return result


def apply_out(
    records: Records,
    collections: Collections,
    today: datetime.date,
    now_iso: str,
    bin_types: Any = None,
) -> tuple[Records, datetime.date | None]:
    """Segna fuori la prossima raccolta non conclusa (da oggi in poi)."""
    target = None
    for date in sorted(collections):
        if (
            date >= today
            and _has_bin(collections, date, bin_types)
            and status_of(records, date) != STATUS_RIENTRATO
        ):
            target = date
            break
    if target is None:
        return records, None
    new = copy.deepcopy(records)
    record = new.setdefault(target.isoformat(), {})
    record["stato"] = STATUS_FUORI
    record.setdefault("fuori_il", now_iso)
    record.pop("rientrato_il", None)
    record.pop("promemoria_rientro_inviato_il", None)
    return new, target


def apply_in(
    records: Records,
    collections: Collections,
    today: datetime.date,
    now_iso: str,
    bin_types: Any = None,
) -> tuple[Records, datetime.date | None]:
    """Segna rientrato: la raccolta fuori piu' vecchia, o quella di oggi."""
    target = None
    for date in sorted(collections):
        if (
            date <= today
            and _has_bin(collections, date, bin_types)
            and status_of(records, date) == STATUS_FUORI
        ):
            target = date
            break
    if target is None and _has_bin(collections, today, bin_types):
        # Bidone fuori senza conferma: il rientro chiude comunque il ciclo.
        if status_of(records, today) == STATUS_RIENTRATO:
            return records, None
        target = today
    if target is None:
        return records, None
    new = copy.deepcopy(records)
    record = new.setdefault(target.isoformat(), {})
    record["stato"] = STATUS_RIENTRATO
    record["rientrato_il"] = now_iso
    return new, target


def apply_cancel(
    records: Records,
    collections: Collections,
    today: datetime.date,
    reset_days: int = DEFAULT_RESET_DAYS,
    bin_types: Any = None,
) -> tuple[Records, datetime.date | None]:
    """Annulla la conferma della raccolta corrente (torna da confermare)."""
    state = relevant_state(records, collections, today, reset_days, bin_types)
    date = state["data"]
    if date is None or date.isoformat() not in records:
        return records, None
    new = copy.deepcopy(records)
    del new[date.isoformat()]
    return new, date


def expire_records(
    records: Records,
    today: datetime.date,
    reset_days: int = DEFAULT_RESET_DAYS,
    history_days: int = HISTORY_DAYS,
) -> tuple[Records, bool]:
    """Reset automatico a raccolta conclusa e pulizia storico.

    Restituisce (nuovi record, cambiato).
    """
    new: Records = {}
    for key, record in records.items():
        try:
            date = datetime.date.fromisoformat(key)
        except (TypeError, ValueError):
            continue
        if not isinstance(record, dict):
            continue
        if date < today - datetime.timedelta(days=history_days):
            continue
        status = record.get("stato")
        if status not in (STATUS_FUORI, STATUS_RIENTRATO):
            # Solo promemoria inviati, mai confermato: conclusa la
            # raccolta, il ciclo si azzera.
            if date < today:
                continue
        elif status == STATUS_FUORI and date < today - datetime.timedelta(
            days=reset_days
        ):
            # Fuori oltre la grazia senza rientro: reset automatico.
            continue
        new[key] = record
    return new, new != records


def reminders_due(
    records: Records,
    collections: Collections,
    now: datetime.datetime,
    *,
    out_enabled: bool,
    out_time: datetime.time,
    in_enabled: bool,
    in_time: datetime.time,
    reset_days: int = DEFAULT_RESET_DAYS,
    bin_types: Any = None,
) -> list[dict[str, Any]]:
    """Promemoria da inviare ora (fuori non confermato / da rientrare).

    Ogni promemoria parte una sola volta per raccolta (fuori) o una
    volta al giorno (rientro, finche' resta fuori entro la grazia):
    i flag di invio stanno nei record e li segna mark_reminder_sent
    solo dopo un invio riuscito.
    """
    today = now.date()
    due: list[dict[str, Any]] = []

    if out_enabled:
        tomorrow = today + datetime.timedelta(days=1)
        for date in (today, tomorrow):
            types = bin_types_on(collections, date, bin_types)
            if not types or status_of(records, date) != STATUS_DA_CONFERMARE:
                continue
            record = records.get(date.isoformat()) or {}
            if record.get("promemoria_fuori_inviato_il"):
                continue
            if date == tomorrow and now.time() >= out_time:
                due.append({"tipo": "fuori", "data": date, "rifiuti": list(types)})
            elif date == today and (
                MORNING_CATCHUP_START <= now.time() < MORNING_CATCHUP_END
            ):
                due.append({"tipo": "fuori", "data": date, "rifiuti": list(types)})

    if in_enabled and now.time() >= in_time:
        for offset in range(reset_days, -1, -1):
            date = today - datetime.timedelta(days=offset)
            types = bin_types_on(collections, date, bin_types)
            if not types or status_of(records, date) != STATUS_FUORI:
                continue
            record = records.get(date.isoformat()) or {}
            if record.get("promemoria_rientro_inviato_il") == today.isoformat():
                continue
            # Un solo promemoria di rientro alla volta: il piu' vecchio.
            due.append({"tipo": "rientro", "data": date, "rifiuti": list(types)})
            break

    return due


def mark_reminder_sent(
    records: Records, tipo: str, date: datetime.date, today: datetime.date
) -> Records:
    new = copy.deepcopy(records)
    record = new.setdefault(date.isoformat(), {})
    record.setdefault("stato", STATUS_DA_CONFERMARE)
    if tipo == "fuori":
        record["promemoria_fuori_inviato_il"] = today.isoformat()
    else:
        record["promemoria_rientro_inviato_il"] = today.isoformat()
    return new


def _elenco(types: list[str]) -> str:
    return " ".join(
        f"{TYPE_ICONS.get(t, '🗑️')} {t.capitalize()}" for t in types
    )


def _quando(date: datetime.date, today: datetime.date) -> str:
    if date == today:
        return "oggi"
    if date == today + datetime.timedelta(days=1):
        return "domani"
    if date == today - datetime.timedelta(days=1):
        return "ieri"
    return f"{_WEEKDAYS_IT[date.weekday()]} {date.day}/{date.month}"


def build_bin_reminder(
    tipo: str,
    date: datetime.date,
    types: list[str],
    place: str,
    today: datetime.date,
) -> tuple[str, str]:
    """Titolo e messaggio del promemoria bidone non confermato."""
    elenco = _elenco(types)
    quando = _quando(date, today)
    if tipo == "fuori":
        title = "⚠️ Bidone non confermato fuori"
        if date == today:
            message = (
                f"Raccolta oggi ({place}): il bidone non risulta "
                f"confermato fuori. {elenco}"
            )
        else:
            message = (
                f"Raccolta {quando} ({place}): il bidone non risulta "
                f"ancora fuori. Porta fuori: {elenco}"
            )
    else:
        title = "⚠️ Bidone da rientrare"
        message = (
            f"Il bidone della raccolta di {quando} ({place}) risulta "
            f"ancora fuori: riportalo dentro. {elenco}"
        )
    return title, message
