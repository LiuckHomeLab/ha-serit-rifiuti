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

Formato Valeggio sul Mincio (13 pagine: 1 informativa + 12 mesi):
- Una pagina per mese, Zona A a sinistra (x < 270), giorno e numero al
  centro (x ~275-350), Zona B a destra (x 390-630); note a x >= 630 e
  legenda a y > 900 vengono ignorate.
- Le raccolte sono stampate sulla stessa riga del giorno (top entro
  ~1 pt da quello dell'etichetta giorno, cioe' ~24 pt sotto il giorno
  precedente): vengono assegnate alla riga con top piu' vicino.
- Su alcune righe la grafica decorativa (giochi, hashtag) si sovrappone
  al testo e l'estrazione parole fonde le lettere. Le parole reali pero'
  restano distinguibili dal corpo carattere: etichette giorno 15 pt,
  raccolte 14-15 pt, decorazioni 11 o 27 pt. Filtrando per dimensione
  (extract_words con extra_attrs) tutte le righe 2026 si leggono per
  intero, incluse quelle oscurate a occhio nell'estrazione semplice
  (es. 16 e 18 febbraio): nessuna data viene dedotta o inventata, e se
  una riga manca davvero il parser solleva ValueError come per il
  formato standard.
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
MESI = [
    "GENNAIO", "FEBBRAIO", "MARZO", "APRILE", "MAGGIO", "GIUGNO",
    "LUGLIO", "AGOSTO", "SETTEMBRE", "OTTOBRE", "NOVEMBRE", "DICEMBRE",
]
GIORNI_MAIUSCOLI = [g.upper() for g in GIORNI]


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
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        if len(pdf.pages) == 13:
            return _parse_valeggio(pdf, year)
        return _parse_standard(pdf, year)


def _parse_standard(pdf, year: int) -> dict[str, dict[str, list[str]]]:
    """Formato standard: 28 pagine, 2 pagine per mese."""
    result: dict[str, dict[str, list[str]]] = {}
    if True:
        if len(pdf.pages) < FIRST_MONTH_PAGE + 24:
            raise ValueError(
                f"PDF con {len(pdf.pages)} pagine: attese almeno "
                f"{FIRST_MONTH_PAGE + 24} (12 mesi x 2 pagine) "
                "oppure 13 (formato Valeggio)"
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


def _parse_valeggio(pdf, year: int) -> dict[str, dict[str, list[str]]]:
    """Formato Valeggio sul Mincio: 13 pagine, 1 pagina per mese.

    Vedi docstring del modulo per layout e gestione delle righe
    oscurate dalla grafica decorativa (filtro per corpo carattere,
    nessuna data dedotta: righe mancanti = ValueError).
    """
    result: dict[str, dict[str, list[str]]] = {}
    for month in range(1, 13):
        words = pdf.pages[month].extract_words(extra_attrs=["size"])
        if not any(
            w["text"] == MESI[month - 1] and w["top"] < 100 and w["size"] > 25
            for w in words
        ):
            raise ValueError(
                f"Pagina {month + 1}: titolo {MESI[month - 1]} non trovato. "
                "Layout Valeggio cambiato?"
            )
        if not any(w["text"] == str(year) and w["top"] < 60 for w in words):
            raise ValueError(
                f"{MESI[month - 1]}: anno {year} non stampato in testa. "
                "Anno sbagliato o layout cambiato?"
            )
        # Intestazioni zona in testa pagina (escluse le note a destra).
        zones: list[tuple[str, float]] = []
        for word in words:
            if word["text"].upper() != "ZONA" or word["top"] > 90:
                continue
            if word["x0"] >= 630:
                continue
            label = None
            for other in words:
                if (
                    other["x0"] > word["x1"]
                    and abs(other["top"] - word["top"]) < 6
                    and other["x0"] < 630
                ):
                    if label is None or other["x0"] < label["x0"]:
                        label = other
            if label is not None:
                zones.append(
                    (label["text"].upper().strip('.,"“”'), word["x0"])
                )
        zones.sort(key=lambda z: z[1])
        labels = [z[0] for z in zones]
        if len(labels) != 2 or len(set(labels)) != 2:
            raise ValueError(
                f"{MESI[month - 1]}: attese 2 colonne-zona, "
                f"trovate {labels}. Layout Valeggio cambiato?"
            )

        # Righe-giorno: etichetta 15 pt al centro, numero a destra.
        rows: list[tuple[float, str, int]] = []
        for word in words:
            if (
                word["text"] in GIORNI_MAIUSCOLI
                and 260 < word["x0"] < 360
                and 100 < word["top"] < 900
                and abs(word["size"] - 15) < 0.6
            ):
                numbers = [
                    o
                    for o in words
                    if abs(o["top"] - word["top"]) < 3
                    and word["x1"] < o["x0"] < 360
                    and o["text"].isdigit()
                    and abs(o["size"] - 15) < 0.6
                ]
                if numbers:
                    rows.append(
                        (word["top"], word["text"], int(numbers[0]["text"]))
                    )
        rows.sort()
        ndays = (
            datetime.date(year + (month == 12), month % 12 + 1, 1)
            - datetime.date(year, month, 1)
        ).days
        found = [num for _, _, num in rows]
        if found != list(range(1, ndays + 1)):
            missing = [d for d in range(1, ndays + 1) if d not in found]
            raise ValueError(
                f"Mese {month}/{year} (Valeggio): righe-giorno {found}, "
                f"attese 1-{ndays} (mancanti: {missing}). "
                "Layout del PDF cambiato?"
            )

        for top, weekday_name, day in rows:
            date = datetime.date(year, month, day)
            expected = GIORNI_MAIUSCOLI[date.weekday()]
            if weekday_name != expected:
                raise ValueError(
                    f"{date.isoformat()}: il PDF dice '{weekday_name}', "
                    f"il calendario '{expected}'. "
                    "Anno sbagliato o layout cambiato?"
                )
            entry: dict[str, list[str]] = {label: [] for label in labels}
            # Raccolte sulla stessa riga del giorno, corpo 14-15 pt:
            # esclude decorazioni (11/27 pt), note (x >= 630) e
            # legenda (y > 900).
            collections = [
                w
                for w in words
                if w["text"] in KEYWORDS
                and abs(w["top"] - top) < 8
                and w["top"] < 900
                and 13.5 <= w["size"] <= 15.5
            ]
            for word in sorted(collections, key=lambda w: w["x0"]):
                if 40 <= word["x0"] < 270:
                    zona = labels[0]
                elif 390 <= word["x0"] < 630:
                    zona = labels[1]
                else:
                    continue
                if word["text"] not in entry[zona]:
                    entry[zona].append(word["text"])
            result[date.isoformat()] = entry
    return result


def zones_in(data: dict[str, dict[str, list[str]]]) -> list[str]:
    """Etichette zona presenti nei dati parsati, in ordine di colonna."""
    for entry in data.values():
        return list(entry.keys())
    return []
