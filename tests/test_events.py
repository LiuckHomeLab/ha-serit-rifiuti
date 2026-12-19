"""Test logica pura Waste Collection Calendar (calendario/orario), fuori da HA."""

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

from events import (  # noqa: E402
    collection_description,
    collection_summary,
    effective_option,
    event_dates,
    form_value,
    normalize_notify_time,
    parse_notify_time,
    preserved_calendar_options,
    preserved_options,
)


def test_collection_summary_and_description():
    types = ["plastica", "carta"]
    assert collection_summary(types) == "Plastica + Carta"
    desc = collection_description(types, "Raccolta rifiuti Mozzecane Zona A")
    assert "🧴 Plastica" in desc and "📄 Carta" in desc
    assert "Mozzecane Zona A" in desc
    assert collection_summary(["secco"]) == "Secco"


def test_event_dates_boundaries():
    # Intervallo [1 gen 00:00, 8 gen 00:00): 8 gennaio escluso.
    dates = event_dates(dt.datetime(2027, 1, 1), dt.datetime(2027, 1, 8))
    assert dates == [dt.date(2027, 1, d) for d in range(1, 8)]
    # Fine a metà giornata: quel giorno è incluso.
    dates = event_dates(
        dt.datetime(2027, 1, 1, 12), dt.datetime(2027, 1, 3, 12)
    )
    assert dates == [dt.date(2027, 1, d) for d in (1, 2, 3)]
    assert event_dates(dt.datetime(2027, 1, 3), dt.datetime(2027, 1, 3)) == []
    # Tetto giorni.
    dates = event_dates(
        dt.datetime(2027, 1, 1), dt.datetime(2029, 1, 1), max_days=10
    )
    assert len(dates) == 10


def test_notify_time_default_preserved_and_custom():
    # Default esistente per chi già usa l'integrazione.
    assert parse_notify_time(None) == dt.time(20, 0)
    assert parse_notify_time("") == dt.time(20, 0)
    assert parse_notify_time("non-un-orario") == dt.time(20, 0)
    assert parse_notify_time("19:30:00") == dt.time(19, 30)
    assert parse_notify_time("07:15") == dt.time(7, 15)
    assert normalize_notify_time("19:30") == "19:30:00"
    assert normalize_notify_time(None) == "20:00:00"


def test_effective_option_cleared_stays_cleared():
    data = {"pdf_url": "https://example.invalid/x.pdf", "notify_targets": ["notify.a"]}
    assert effective_option({"pdf_url": ""}, data, "pdf_url", None) == ""
    assert effective_option({"notify_targets": []}, data, "notify_targets", []) == []
    assert effective_option({"notify_enabled": False}, {"notify_enabled": True},
                            "notify_enabled", True) is False
    assert effective_option({}, data, "pdf_url", None) == data["pdf_url"]
    assert effective_option({}, {}, "notify_time", "20:00:00") == "20:00:00"


def test_preserved_calendar_options():
    current = {"calendario": "Mozzecane Zona A e B", "comune": "Mozzecane",
               "zona": "A", "pdf_url": ""}
    defaults = {"calendario": "X", "comune": "Y", "zona": "B", "pdf_url": "z"}
    kept = preserved_calendar_options(current, defaults)
    assert kept == current  # pdf_url svuotato resta svuotato
    kept = preserved_calendar_options({"zona": "B"}, defaults)
    assert kept["zona"] == "B" and kept["calendario"] == "X"


def test_preserved_options_all_sections():
    # Salvare una sezione conserva le altre, anche svuotate.
    current = {"notify_targets": [], "bin_reminder_targets": ["notify.a"],
               "bin_reminder_enabled": True, "pdf_url": ""}
    defaults = {"notify_targets": ["notify.x"], "bin_reminder_targets": [],
                "bin_reminder_enabled": False, "pdf_url": "z",
                "bin_reset_days": 2}
    kept = preserved_options(current, defaults, tuple(defaults))
    assert kept["notify_targets"] == []  # svuotato resta svuotato
    assert kept["bin_reminder_targets"] == ["notify.a"]
    assert kept["bin_reminder_enabled"] is True
    assert kept["pdf_url"] == ""
    assert kept["bin_reset_days"] == 2  # assente: default


def test_form_value_keeps_submitted_toggle_on_error():
    # Regressione v1.4.2: promemoria bidone fuori acceso ma senza
    # destinatari -> errore bin_targets_required e form ripresentato
    # con i valori salvati (toggle spento): sembrava non restare
    # selezionato. Il valore appena inserito deve vincere.
    submitted = {"bin_reminder_enabled": True, "bin_reminder_targets": []}
    assert form_value(submitted, "bin_reminder_enabled", False) is True
    assert form_value(submitted, "bin_reminder_targets", ["notify.a"]) == []
    # Senza invio (prima apertura) resta il valore salvato/default.
    assert form_value(None, "bin_reminder_enabled", False) is False
    assert form_value({}, "bin_reminder_enabled", True) is True
