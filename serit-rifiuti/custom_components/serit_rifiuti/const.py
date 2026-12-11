"""Costanti dell'integrazione Serit Rifiuti."""

DOMAIN = "serit_rifiuti"

CONF_ZONA = "zona"
CONF_PDF_URL = "pdf_url"

ZONA_A = "A"
ZONA_B = "B"

# Pagina Serit con l'elenco dei calendari annuali: da qui l'integrazione
# ricava automaticamente il link al PDF dell'anno corrente.
CALENDARI_URL = "https://www.serit.info/calendari/"
# Testo da cercare nel link del PDF per individuare il comune.
COMUNE_LINK_HINT = "mozzecane"

DEFAULT_NAME = "Raccolta rifiuti Mozzecane"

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
