"""Test export ICS Waste Collection Calendar, fuori da HA."""

import datetime as dt
import pathlib
import sys

sys.path.insert(
    0,
    str(
        pathlib.Path(__file__).resolve().parents[1]
        / "custom_components"
        / "serit_rifiuti"
    ),
)

from ics import build_ics, count_events, escape_text, fold_line, ics_filename  # noqa: E402

STAMP = dt.datetime(2026, 12, 19, 7, 20, tzinfo=dt.timezone.utc)
COLLECTIONS = {
    dt.date(2026, 12, 21): ["plastica", "carta"],
    dt.date(2026, 12, 22): ["umido"],
    dt.date(2026, 12, 23): [],
}


def _build(collections=COLLECTIONS, **kwargs):
    return build_ics(
        collections,
        calendar_name="Raccolta rifiuti Mozzecane Zona A",
        place="Mozzecane Zona A",
        timezone_name="Europe/Rome",
        dtstamp=STAMP,
        uid_scope="entry123",
        **kwargs,
    )


def test_ics_structure_and_events():
    text = _build()
    assert text.startswith("BEGIN:VCALENDAR\r\n")
    assert text.endswith("END:VCALENDAR\r\n")
    assert "\n" not in text.replace("\r\n", "")  # solo CRLF
    assert count_events(text) == 2  # giorno senza raccolta omesso
    assert "X-WR-CALNAME:Raccolta rifiuti Mozzecane Zona A" in text
    assert "X-WR-TIMEZONE:Europe/Rome" in text
    assert "REFRESH-INTERVAL;VALUE=DURATION:PT12H" in text
    # Evento giornaliero: date, fine esclusiva il giorno dopo.
    assert "DTSTART;VALUE=DATE:20261221" in text
    assert "DTEND;VALUE=DATE:20261222" in text
    assert "DTSTAMP:20261219T072000Z" in text
    assert "SUMMARY:Raccolta rifiuti: Plastica + Carta" in text
    assert "LOCATION:Mozzecane Zona A" in text
    assert "CATEGORIES:PLASTICA\\,CARTA" in text
    unfolded = text.replace("\r\n ", "")
    assert "Porta fuori:" in unfolded and "Plastica" in unfolded
    assert "Comune/zona: Mozzecane Zona A" in unfolded


def test_ics_uid_stable_no_duplicates():
    first = _build()
    # Riesportazione con tipi cambiati: stesso UID, evento aggiornato.
    changed = _build({dt.date(2026, 12, 21): ["vetro"]})
    uid = "UID:serit-rifiuti-entry123-20261221@serit-rifiuti"
    assert uid in first and uid in changed
    assert "SUMMARY:Raccolta rifiuti: Vetro" in changed
    # Tipi duplicati nella stessa data uniti una volta sola.
    dup = _build({dt.date(2026, 12, 21): ["carta", "carta", "umido"]})
    assert count_events(dup) == 1
    assert "SUMMARY:Raccolta rifiuti: Carta + Umido" in dup


def test_ics_escaping_and_folding():
    assert escape_text("a;b,c\\d\ne") == "a\\;b\\,c\\\\d\\ne"
    long_line = "DESCRIPTION:" + "🧴 Plastica, " * 20
    folded = fold_line(long_line)
    assert all(len(line.encode("utf-8")) <= 75 for line in folded)
    assert folded[1].startswith(" ")
    # Ricomponendo (togliendo CRLF+spazio) si riottiene la riga.
    assert "\r\n".join(folded).replace("\r\n ", "") == long_line
    assert fold_line("SUMMARY:Breve") == ["SUMMARY:Breve"]


def test_ics_filename_and_naive_dtstamp():
    assert (
        ics_filename("Raccolta rifiuti Mozzecane Zona A")
        == "raccolta-rifiuti-mozzecane-zona-a.ics"
    )
    try:
        build_ics(
            {},
            calendar_name="X",
            place="Y",
            timezone_name=None,
            dtstamp=dt.datetime(2026, 1, 1),
            uid_scope="e",
        )
    except ValueError:
        pass
    else:
        raise AssertionError("dtstamp naive deve essere rifiutato")
    empty = _build({})
    assert count_events(empty) == 0 and "BEGIN:VCALENDAR" in empty
