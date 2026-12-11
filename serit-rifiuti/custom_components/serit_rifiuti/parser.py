"""Parser del calendario rifiuti Serit in PDF.

Struttura del PDF (verificata sul calendario Mozzecane 2026):
- 28 pagine quadrate; le pagine 3-26 sono i 12 mesi, 2 pagine per mese.
- Ogni riga-giorno ha il nome del giorno a sinistra (x ~ 52) e la
  raccolta in una di due colonne: Zona A (x < 262) o Zona B (x >= 262).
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
BOUNDARY_X = 262  # confine tra colonna Zona A e colonna Zona B
MAX_X = 420  # oltre ci sono le note informative, non le raccolte
FIRST_MONTH_PAGE = 3  # pagine 0-2: copertina, istruzioni, tipologie


def year_from_url(url: str) -> int | None:
    """Ricava l'anno dal nome del file PDF, es. ...-2026.pdf."""
    match = re.search(r"(20\d{2})\.pdf", url, re.IGNORECASE)
    return int(match.group(1)) if match else None


def parse_pdf(data: bytes, year: int) -> dict[str, dict[str, list[str]]]:
    """Parsa il PDF e restituisce {data_iso: {"A": [...], "B": [...]}}.

    I tipi sono i nomi stampati sul PDF (maiuscoli), nell'ordine di stampa.
    Solleva ValueError se la struttura non corrisponde a quella attesa.
    """
    result: dict[str, dict[str, list[str]]] = {}
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        if len(pdf.pages) < FIRST_MONTH_PAGE + 24:
            raise ValueError(
                f"PDF con {len(pdf.pages)} pagine: attese almeno "
                f"{FIRST_MONTH_PAGE + 24} (12 mesi x 2 pagine)"
            )
        for month in range(1, 13):
            pages = [
                pdf.pages[FIRST_MONTH_PAGE + (month - 1) * 2],
                pdf.pages[FIRST_MONTH_PAGE + (month - 1) * 2 + 1],
            ]
            page_words = [page.extract_words() for page in pages]
            rows: list[tuple[int, dict]] = []
            for page_idx, words in enumerate(page_words):
                for word in words:
                    if word["text"].lower() in GIORNI and word["x0"] < 100:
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
                if weekday_word["text"].lower() != expected:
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
                entry: dict[str, list[str]] = {"A": [], "B": []}
                for word in page_words[page_idx]:
                    text = word["text"].upper().strip(".,")
                    if (
                        text in KEYWORDS
                        and y_top <= word["top"] < y_bottom
                        and 100 < word["x0"] < MAX_X
                    ):
                        zona = "A" if word["x0"] < BOUNDARY_X else "B"
                        if text not in entry[zona]:
                            entry[zona].append(text)
                result[date.isoformat()] = entry
    return result
