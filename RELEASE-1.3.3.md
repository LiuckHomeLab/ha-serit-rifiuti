# Serit Rifiuti v1.3.3

- Supporto **Valeggio sul Mincio**: il suo PDF ha un layout diverso
  (13 pagine, una per mese, Zona A a sinistra e Zona B a destra) e ora
  viene letto da un parser dedicato, con la stessa validazione
  giorno/data del formato standard.
- Le righe oscurate dalla grafica decorativa (giochi e hashtag
  sovrapposti al testo) vengono recuperate filtrando le parole per
  corpo carattere: nessuna data dedotta, se una riga manca davvero la
  validazione segnala l'errore.
