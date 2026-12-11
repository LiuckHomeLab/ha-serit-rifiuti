"""Parser del calendario rifiuti Serit in PDF.

Struttura del PDF (verificata sui calendari Serit 2026, ~45 comuni):
- 28 pagine quadrate; le pagine 3-26 sono i 12 mesi, 2 pagine per mese.
- Ogni riga-giorno ha il nome del giorno a sinistra (x ~ 55) e la
  raccolta in una o due colonne-zona. Le intestazioni di colonna
  ("ZONA A", "ZONA BLU", ...) sono stampate in testa alla pagina del
  mese e vengono rilevate automaticamente; i calendari a zona unica
  non hanno intestazione e usano la zona "UNICA".
- Le note informative a destra (x >= 420) vengono ignorate.

Il parser valida il risultato confrontando il nome del giorno stampato
con il calendario reale: se il layout del PDF cambia, solleva ValueError
invece di restituire date sbagliate.
"""

from __future__ import annotations

import datetime
import io
import re

import pdfplumber

GIORNI = ["lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica"]
KEYWORDS = {"UMIDO", "SECCO", "CARTA", "PLASTICA", "LATTINE", "VERDE", "VETRO"}
MAX_X = 420  # oltre ci sono le note informative, non le raccolte
FIRST_MONTH_PAGE = 3  # pagine 0-2: copertina, istruzioni, tipologie
ZONA_UNICA = "UNICA"


def year_from_url(url: str) -> int | None:
    """Ricava l'anno dal nome del file PDF, es. ...-2026.pdf."""
    match = re.search(r"(20\d{2})", url.rsplit("/", 1)[-1])
    return int(match.group(1)) if match else None


def _detect_zones(words: list[dict]) -> list[tuple[str, float]]:
    """Rileva le colonne-zona dalle intestazioni "ZONA X" della pagina.

    Restituisce [(etichetta, centro_x), ...] ordinate da sinistra a
    destra, oppure [(ZONA_UNICA, 0)] se non c'e' intestazione.
    """
    zones: list[tuple[str, float]] = []
    for word in words:
        if word["text"].upper() != "ZONA":
            continue
        if word["top"] > 90 or not 100 < word["x0"] < MAX_X:
            continue
        label = None
        for other in words:
            if (
                other["x0"] > word["x1"]
                and abs(other["top"] - word["top"]) < 6
                and other["x0"] < MAX_X
            ):
                if label is None or other["x0"] < label["x0"]:
                    label = other
        if label is not None:
            center = (word["x0"] + label["x1"]) / 2
            zones.append((label["text"].upper().strip('.,"“”'), center))
    zones.sort(key=lambda z: z[1])
    seen: list[tuple[str, float]] = []
    for zona in zones:
        if zona[0] not in [z[0] for z in seen]:
            seen.append(zona)
    return seen or [(ZONA_UNICA, 0.0)]


def parse_pdf(data: bytes, year: int) -> dict[str, dict[str, list[str]]]:
    """Parsa il PDF e restituisce {data_iso: {zona: [tipi...]}}.

    Le zone sono le etichette stampate sul PDF ("A", "B", "BLU", ...)
    oppure "UNICA" per i calendari a zona singola. I tipi sono i nomi
    stampati sul PDF (maiuscoli), nell'ordine di stampa.
    Solleva ValueError se la struttura non corrisponde a quella attesa.
    """
    result: dict[str, dict[str, list[str]]] = {}
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        if len(pdf.pages) < FIRST_MONTH_PAGE + 24:
            raise ValueError(
                f"PDF con {len(pdf.pages)} pagine: attese almeno "
                f"{FIRST_MONTH_PAGE + 24} (12 mesi x 2 pagine)"
            )
        zones = _detect_zones(pdf.pages[FIRST_MONTH_PAGE].extract_words())
        if len(zones) > 2:
            raise ValueError(f"Troppe colonne-zona rilevate: {zones}")
        boundary = (zones[0][1] + zones[1][1]) / 2 if len(zones) == 2 else None

        for month in range(1, 13):
            pages = [
                pdf.pages[FIRST_MONTH_PAGE + (month - 1) * 2],
                pdf.pages[FIRST_MONTH_PAGE + (month - 1) * 2 + 1],
            ]
            page_words = [page.extract_words() for page in pages]
            rows: list[tuple[int, dict]] = []
            for page_idx, words in enumerate(page_words):
                for word in words:
                    text = word["text"].lower()
                    if word["x0"] < 100 and any(
                        text.startswith(giorno) for giorno in GIORNI
                    ):
                        rows.append((page_idx, word))
            rows.sort(key=lambda r: (r[0], r[1]["top"]))

            if month == 12:
                ndays = 31
            else:
                ndays = (
                    datetime.date(year, month + 1, 1) - datetime.date(year, month, 1)
                ).days
            if len(rows) != ndays:
                raise ValueError(
                    f"Mese {month}/{year}: trovate {len(rows)} righe-giorno, "
                    f"attese {ndays}. Layout del PDF cambiato?"
                )

            for idx, (page_idx, weekday_word) in enumerate(rows):
                date = datetime.date(year, month, idx + 1)
                expected = GIORNI[date.weekday()]
                if not weekday_word["text"].lower().startswith(expected):
                    raise ValueError(
                        f"{date.isoformat()}: il PDF dice "
                        f"'{weekday_word['text']}', il calendario '{expected}'. "
                        "Anno sbagliato o layout cambiato?"
                    )
                same_page = [r[1] for r in rows if r[0] == page_idx]
                pos = same_page.index(weekday_word)
                y_top = weekday_word["top"] - 2
                y_bottom = (
                    same_page[pos + 1]["top"] - 2
                    if pos + 1 < len(same_page)
                    else float("inf")
                )
                entry: dict[str, list[str]] = {label: [] for label, _ in zones}
                for word in page_words[page_idx]:
                    text = word["text"].upper().strip(".,")
                    if (
                        text in KEYWORDS
                        and y_top <= word["top"] < y_bottom
                        and 100 < word["x0"] < MAX_X
                    ):
                        if boundary is None:
                            zona = zones[0][0]
                        else:
                            zona = (
                                zones[0][0]
                                if word["x0"] < boundary
                                else zones[1][0]
                            )
                        if text not in entry[zona]:
                            entry[zona].append(text)
                result[date.isoformat()] = entry
    return result


def zones_in(data: dict[str, dict[str, list[str]]]) -> list[str]:
    """Etichette zona presenti nei dati parsati, in ordine di colonna."""
    for entry in data.values():
        return list(entry.keys())
    return []
