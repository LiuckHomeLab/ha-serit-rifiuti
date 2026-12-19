"""Catalogo dei calendari Gespa (ex Serit).

Dal 1 giugno 2026 Serit e' diventata Gespa S.p.A. La pagina ufficiale
dei calendari e' ora su gespaspa.it, ma i PDF possono ancora essere
ospitati su serit.info e la vecchia pagina puo' restare online: il
catalogo viene quindi letto da entrambe le fonti (Gespa prima) e
unito, cosi' un cambio di sito o di etichetta non interrompe il
servizio. Se nessuna fonte risponde, chi chiama usa la cache e
segnala il problema in Repairs.
"""

from __future__ import annotations

import html as html_lib
import re
import unicodedata
from dataclasses import dataclass

GESPA_CALENDARI_URL = "https://gespaspa.it/it/page/calendari"
SERIT_CALENDARI_URL = "https://www.serit.info/calendari/"
CALENDARI_URLS = (GESPA_CALENDARI_URL, SERIT_CALENDARI_URL)
# Compatibilita' con il nome storico usato dal resto del codice.
CALENDARI_URL = GESPA_CALENDARI_URL

# Vecchia pagina Serit (Elementor).
_ELEMENTOR_TITLE_RE = re.compile(
    r'class="elementor-accordion-title"[^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
# Nuova pagina Gespa: <details><summary>...<span>Comune</span></summary>.
_SUMMARY_RE = re.compile(
    r"<summary[^>]*>(.*?)</summary>", re.IGNORECASE | re.DOTALL
)
_LINK_RE = re.compile(
    r'<a\s+[^>]*href="([^"]+\.pdf(?:\?[^"]*)?)"[^>]*>(.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
_TAG_RE = re.compile(r"<[^>]+>")


@dataclass(frozen=True)
class Calendario:
    """Un calendario scaricabile dal sito Gespa/Serit."""

    label: str  # es. "Bussolengo – Zona A"
    comune: str  # es. "Bussolengo"
    url: str

    @property
    def filename(self) -> str:
        return self.url.rsplit("/", 1)[-1]


def _clean(text: str) -> str:
    text = _TAG_RE.sub(" ", text)
    text = html_lib.unescape(text)
    text = text.replace("“", "").replace("”", "").replace('"', "")
    return re.sub(r"\s+", " ", text).strip(" -–+")


def normalize_label(text: str) -> str:
    """Forma confrontabile di un'etichetta: minuscole, senza accenti
    ne' punteggiatura, spazi singoli. "Mozzecane – Zona A e B" e
    "mozzecane zona a e b" coincidono."""
    decomposed = unicodedata.normalize("NFKD", text)
    ascii_text = "".join(
        ch for ch in decomposed if not unicodedata.combining(ch)
    )
    return re.sub(r"[^a-z0-9]+", " ", ascii_text.lower()).strip()


def parse_catalog(page_html: str) -> list[Calendario]:
    """Estrae l'elenco dei calendari da una pagina Gespa o Serit.

    Riconosce sia la struttura Gespa (<details>/<summary>) sia la
    vecchia struttura Serit (accordion Elementor): il titolo piu'
    recente prima di un link PDF e' il comune di quel calendario.
    Logo, nome e contatti della pagina sono ignorati.
    """
    events: list[tuple[int, str, str, str]] = []
    for regex in (_ELEMENTOR_TITLE_RE, _SUMMARY_RE):
        for match in regex.finditer(page_html):
            title = _clean(match.group(1))
            if title:
                events.append((match.start(), "title", title, ""))
    for match in _LINK_RE.finditer(page_html):
        url = html_lib.unescape(match.group(1))
        events.append(
            (match.start(), "link", _clean(match.group(2)), url)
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


def merge_catalogs(*catalogs: list[Calendario]) -> list[Calendario]:
    """Unisce i cataloghi Gespa e Serit senza duplicare gli URL.

    A parita' di URL vince la prima fonte (Gespa). Etichette uguali
    con URL diversi (anni diversi) restano entrambe: chi sceglie
    prende l'anno piu' recente.
    """
    seen: dict[str, Calendario] = {}
    for catalog in catalogs:
        for item in catalog:
            seen.setdefault(item.url, item)
    return sorted(seen.values(), key=lambda c: c.label.lower())


def find_candidates(
    catalog: list[Calendario],
    label: str,
    comune: str = "",
    zona: str = "",
) -> list[Calendario]:
    """Calendari corrispondenti alla configurazione salvata.

    Ordine di preferenza: etichetta identica, etichetta normalizzata
    (punteggiatura/accenti cambiati), infine comune + zona contenuti
    nell'etichetta (es. "Mozzecane Zona A e B" diventato
    "Mozzecane – Zone A/B"). Se il ripiego per comune/zona e'
    ambiguo tra comuni diversi non viene usato: meglio segnalare
    in Repairs che scaricare il calendario sbagliato.
    """
    exact = [c for c in catalog if c.label == label]
    if exact:
        return exact
    wanted = normalize_label(label)
    normalized = [c for c in catalog if normalize_label(c.label) == wanted]
    if normalized:
        return normalized
    comune_norm = normalize_label(comune)
    if not comune_norm:
        return []
    by_comune = [
        c
        for c in catalog
        if normalize_label(c.comune) == comune_norm
        or normalize_label(c.label).startswith(comune_norm + " ")
        or normalize_label(c.label) == comune_norm
    ]
    if not by_comune:
        return []
    zona_norm = normalize_label(zona)
    if zona_norm and zona_norm != "unica":
        with_zona = [
            c
            for c in by_comune
            if re.search(
                rf"\bzona\s+{re.escape(zona_norm)}\b",
                normalize_label(c.label),
            )
            or re.search(
                rf"\b{re.escape(zona_norm)}\b",
                normalize_label(c.label)[len(comune_norm):],
            )
        ]
        if with_zona:
            return with_zona
        # Zona configurata non ritrovata tra le etichette del comune:
        # non indovinare tra calendari di zone diverse.
        return []
    labels = {normalize_label(c.label) for c in by_comune}
    if len(labels) > 1:
        plain = [c for c in by_comune if normalize_label(c.label) == comune_norm]
        return plain
    return by_comune


async def async_fetch_catalog(session) -> list[Calendario]:
    """Legge il catalogo da Gespa e, in parallelo logico, da Serit.

    Una fonte che non risponde non blocca l'altra; solleva l'ultimo
    errore solo se entrambe falliscono o sono vuote.
    """
    catalogs: list[list[Calendario]] = []
    last_error: Exception | None = None
    for url in CALENDARI_URLS:
        try:
            async with session.get(url) as response:
                response.raise_for_status()
                page_html = await response.text()
            catalog = parse_catalog(page_html)
            if catalog:
                catalogs.append(catalog)
            else:
                last_error = ValueError(
                    f"Nessun calendario trovato su {url}"
                )
        except Exception as err:  # noqa: BLE001 - fallback altra fonte
            last_error = err
    if not catalogs:
        raise last_error or ValueError("Catalogo calendari non leggibile")
    return merge_catalogs(*catalogs)
