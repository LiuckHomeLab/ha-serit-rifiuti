"""Catalogo dei calendari Serit dalla pagina serit.info/calendari.

La pagina elenca, per ogni comune, uno o piu' PDF (uno per zona o uno
combinato). Il catalogo viene letto a runtime cosi' nuovi comuni e
nuovi anni compaiono senza aggiornare l'integrazione.
"""

from __future__ import annotations

import html as html_lib
import re
from dataclasses import dataclass

CALENDARI_URL = "https://www.serit.info/calendari/"

_TITLE_RE = re.compile(
    r'class="elementor-accordion-title"[^>]*>([^<]+)</a>', re.IGNORECASE
)
_LINK_RE = re.compile(
    r'<a\s+[^>]*href="([^"]+\.pdf)"[^>]*>([^<]+)</a>', re.IGNORECASE
)


@dataclass(frozen=True)
class Calendario:
    """Un calendario scaricabile dal sito Serit."""

    label: str  # es. "Bussolengo – Zona A"
    comune: str  # es. "Bussolengo"
    url: str

    @property
    def filename(self) -> str:
        return self.url.rsplit("/", 1)[-1]


def _clean(text: str) -> str:
    text = html_lib.unescape(text)
    text = text.replace("“", "").replace("”", "").replace('"', "")
    return re.sub(r"\s+", " ", text).strip(" -–")


def parse_catalog(page_html: str) -> list[Calendario]:
    """Estrae l'elenco dei calendari dalla pagina HTML di Serit."""
    events: list[tuple[int, str, str, str]] = []
    for match in _TITLE_RE.finditer(page_html):
        events.append((match.start(), "title", _clean(match.group(1)), ""))
    for match in _LINK_RE.finditer(page_html):
        events.append(
            (match.start(), "link", _clean(match.group(2)), match.group(1))
        )
    events.sort()

    catalog: list[Calendario] = []
    comune = ""
    for _, kind, text, url in events:
        if kind == "title":
            comune = text
            continue
        if not comune:
            continue
        detail = re.sub(r"^calendario\s*", "", text, flags=re.IGNORECASE)
        detail = detail.strip(" -–")
        if detail and detail.lower() not in comune.lower():
            detail = detail[0].upper() + detail[1:]
            label = f"{comune} – {detail}"
        else:
            label = comune
        comune_pulito = re.sub(
            r"\s+Zona\s+.*$", "", comune, flags=re.IGNORECASE
        ).strip() or comune
        catalog.append(
            Calendario(label=label, comune=comune_pulito, url=url)
        )
    # deduplica per URL mantenendo l'ordine, poi ordina per etichetta
    seen: dict[str, Calendario] = {}
    for item in catalog:
        seen.setdefault(item.url, item)
    return sorted(seen.values(), key=lambda c: c.label.lower())
