"""Export ICS (RFC 5545) del calendario raccolte.

Logica pura, nessuna dipendenza da Home Assistant: testabile fuori da HA.

Gli eventi sono giornalieri (VALUE=DATE): la raccolta non ha un orario
noto, quindi la data non dipende dal fuso orario e non si sposta con
l'ora legale. Il fuso configurato in Home Assistant viene comunque
dichiarato (X-WR-TIMEZONE) e DTSTAMP e' in UTC, come richiede RFC 5545.

L'UID di ogni evento e' stabile per data e configurazione (non dipende
dai tipi di rifiuto): riesportando o riabbonandosi allo stesso URL gli
eventi si aggiornano invece di duplicarsi, anche se i tipi cambiano.
"""

from __future__ import annotations

import datetime
import re
from collections.abc import Mapping

try:  # dentro il package HA
    from .const import TYPE_ICONS
    from .events import collection_description, collection_summary
except ImportError:  # caricamento standalone nei test
    from const import TYPE_ICONS  # type: ignore[no-redef]
    from events import collection_description, collection_summary  # type: ignore[no-redef]

MAX_LINE_OCTETS = 75


def escape_text(value: str) -> str:
    """Escape di un valore TEXT RFC 5545."""
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\n")
    )


def fold_line(line: str) -> list[str]:
    """Piega una riga a max 75 ottetti senza spezzare caratteri UTF-8.

    Le righe di continuazione iniziano con uno spazio (che conta nei
    75 ottetti), come richiede RFC 5545 §3.1.
    """
    if len(line.encode("utf-8")) <= MAX_LINE_OCTETS:
        return [line]
    folded: list[str] = []
    current = ""
    current_octets = 0
    limit = MAX_LINE_OCTETS
    for char in line:
        char_octets = len(char.encode("utf-8"))
        if current_octets + char_octets > limit:
            folded.append(current)
            current = " " + char
            current_octets = 1 + char_octets
            limit = MAX_LINE_OCTETS
        else:
            current += char
            current_octets += char_octets
    if current:
        folded.append(current)
    return folded


def ics_filename(place: str) -> str:
    """Nome file sicuro per il download, es. raccolta-rifiuti-mozzecane-zona-a.ics."""
    slug = re.sub(r"[^a-z0-9]+", "-", place.lower()).strip("-")
    return f"{slug or 'raccolta-rifiuti'}.ics"


def _uid_scope(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", value).strip("-") or "calendario"


def build_ics(
    collections: Mapping[datetime.date, list[str]],
    *,
    calendar_name: str,
    place: str,
    timezone_name: str | None,
    dtstamp: datetime.datetime,
    uid_scope: str,
) -> str:
    """Costruisce il testo ICS (terminazioni CRLF) dalle raccolte date->tipi.

    Date duplicate o tipi ripetuti nella stessa data vengono uniti;
    le date senza raccolta sono omesse.
    """
    if dtstamp.tzinfo is None:
        raise ValueError("dtstamp deve avere il fuso orario")
    stamp = dtstamp.astimezone(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    scope = _uid_scope(uid_scope)

    merged: dict[datetime.date, list[str]] = {}
    for date in sorted(collections):
        types = merged.setdefault(date, [])
        for waste_type in collections[date]:
            if waste_type not in types:
                types.append(waste_type)
    merged = {date: types for date, types in merged.items() if types}

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Waste Collection Calendar//Home Assistant//IT",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{escape_text(calendar_name)}",
    ]
    if timezone_name:
        lines.append(f"X-WR-TIMEZONE:{escape_text(timezone_name)}")
    # Suggerimento ai client in abbonamento: ricontrolla ogni 12 ore,
    # come il refresh del calendario Serit in Home Assistant.
    lines += [
        "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
        "X-PUBLISHED-TTL:PT12H",
    ]

    for date, types in merged.items():
        description = (
            f"{collection_description(types, place)}\n"
            f"Comune/zona: {place}\n"
            "Fonte: calendario ufficiale Gespa (ex Serit), integrazione Waste Collection Calendar."
        )
        categories = ",".join(t.upper() for t in types)
        lines += [
            "BEGIN:VEVENT",
            f"UID:serit-rifiuti-{scope}-{date:%Y%m%d}@serit-rifiuti",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{date:%Y%m%d}",
            f"DTEND;VALUE=DATE:{date + datetime.timedelta(days=1):%Y%m%d}",
            f"SUMMARY:{escape_text('Raccolta rifiuti: ' + collection_summary(types))}",
            f"DESCRIPTION:{escape_text(description)}",
            f"LOCATION:{escape_text(place)}",
            f"CATEGORIES:{escape_text(categories)}",
            "STATUS:CONFIRMED",
            "TRANSP:TRANSPARENT",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")

    folded: list[str] = []
    for line in lines:
        folded.extend(fold_line(line))
    return "\r\n".join(folded) + "\r\n"


def count_events(ics_text: str) -> int:
    """Numero di eventi in un testo ICS generato da build_ics."""
    return ics_text.count("BEGIN:VEVENT")
