"""Costanti dell'integrazione Serit Rifiuti."""

DOMAIN = "serit_rifiuti"

CONF_CALENDARIO = "calendario"
CONF_COMUNE = "comune"
CONF_ZONA = "zona"
CONF_PDF_URL = "pdf_url"
CONF_NOTIFY_ENABLED = "notify_enabled"
CONF_NOTIFY_TIME = "notify_time"
CONF_NOTIFY_TARGETS = "notify_targets"
CONF_NOTIFY_WHEN_EMPTY = "notify_when_empty"

DEFAULT_NOTIFY_TIME = "20:00:00"

# Pagina Serit con l'elenco dei calendari annuali: da qui l'integrazione
# ricava automaticamente il link al PDF dell'anno corrente.
CALENDARI_URL = "https://www.serit.info/calendari/"

# Valori predefiniti per le config entry create prima della v1.3.0,
# quando l'integrazione supportava solo Mozzecane.
DEFAULT_CALENDARIO = "Mozzecane Zona A e B"
DEFAULT_COMUNE = "Mozzecane"
DEFAULT_ZONA = "A"

# Mappa dai nomi stampati sul PDF ai nomi usati nelle entita'
# (minuscoli, compatibili con le automazioni di notifica esistenti).
# "PLASTICA E LATTINE" e' un'unica raccolta: viene esposta come "plastica".
TYPE_MAP = {
    "SECCO": "secco",
    "UMIDO": "umido",
    "CARTA": "carta",
    "PLASTICA": "plastica",
    "LATTINE": "lattine",
    "VERDE": "verde",
    "VETRO": "vetro",
}

TYPE_ICONS = {
    "plastica": "🧴",
    "carta": "📄",
    "vetro": "🍾",
    "umido": "🍌",
    "verde": "🌿",
    "secco": "🗑️",
    "lattine": "🥫",
}

NOTIFY_TITLE = "♻️ Raccolta differenziata"


def build_notification(types: list[str]) -> tuple[str, str]:
    """Titolo e messaggio della notifica serale per la raccolta di domani."""
    if not types:
        return NOTIFY_TITLE, "Domani non è previsto alcun ritiro 🎉"
    elenco = " ".join(
        f"{TYPE_ICONS.get(t, '🗑️')} {t.capitalize()}" for t in types
    )
    return NOTIFY_TITLE, f"Stasera porta fuori: {elenco}"
