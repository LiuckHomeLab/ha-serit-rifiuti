# Serit Rifiuti 1.4.0

Export calendario ICS e conferma bidone fuori/rientrato. Card Lovelace
invariata (solo `CARD_VERSION` allineata alla versione); entità e
servizi nuovi usabili da card entità standard e automazioni.

## Export ICS

- Endpoint autenticato `GET /api/serit_rifiuti/<entry_id>/calendario.ics`
  (percorso esatto nell'attributo `url_export_ics` del calendario;
  con una sola configurazione anche `/api/serit_rifiuti/calendario.ics`).
  Parametri opzionali `giorni_passati` (0–365, default 30) e
  `giorni_futuri` (1–730, default 400).
- Servizio `serit_rifiuti.esporta_calendario_ics` con risposta
  (nome file, numero eventi, URL, testo ICS).
- Eventi giornalieri RFC 5545 (`VALUE=DATE`, fine esclusiva il giorno
  dopo): titolo con i tipi, descrizione con tipi da portare fuori e
  comune/zona, `LOCATION`, categorie, `X-WR-TIMEZONE` dal fuso di
  Home Assistant, `DTSTAMP` UTC, righe piegate a 75 ottetti.
- UID stabili per data e configurazione: riesportando o riabbonandosi
  gli eventi si aggiornano, niente duplicati anche se i tipi cambiano.
- Generato al volo, nessun file in `www/` (sarebbe pubblico): serve
  il login Home Assistant, quindi niente abbonamento diretto da
  calendari esterni con soli URL pubblici senza credenziali.

## Conferma bidone fuori/rientrato

- Nuove entità: `sensor.bidone_raccolta`
  (`da_confermare`/`fuori`/`rientrato`/`nessuna_raccolta`, attributi
  data, tipi, azione richiesta, orari di conferma, prossima raccolta),
  `binary_sensor.bidone_fuori`, pulsanti
  `button.bidone_segna_fuori`, `button.bidone_segna_rientrato`,
  `button.bidone_annulla_conferma` e servizi omonimi
  `serit_rifiuti.segna_bidone_fuori` / `segna_bidone_rientrato` /
  `annulla_conferma_bidone`.
- Stato per raccolta persistito in uno Store dedicato (sopravvive a
  riavvii e refresh del PDF). Priorità: rientro in ritardo, raccolta
  di oggi, raccolta di domani.
- Reset automatico a raccolta conclusa: mai confermato si azzera il
  giorno dopo; fuori mai rientrato resta da rientrare per i giorni di
  grazia configurati (default 2), poi si azzera da solo.
- Promemoria opzionali da *Configura → Conferma bidone*: sera prima
  se non confermato fuori entro l'orario scelto (proposto 21:30,
  recupero una volta la mattina del ritiro 05:00–13:00 se HA era
  spento) e giorno del ritiro se non rientrato entro l'orario scelto
  (proposto 19:00, una volta al giorno finché resta fuori).
  **Disattivati e senza destinatari di default**; un promemoria per
  raccolta/giorno, flag di invio persistiti, nessun duplicato al
  riavvio.
- Salvare una sezione delle opzioni (notifica, bidone, calendario)
  conserva le altre, anche se svuotate.

Test: logica pura ICS/conferma/promemoria (17 test fuori da HA) più
import ed esercizio di coordinator, entità, viste, servizi e options
flow con stub HA. Non ancora provata dentro Home Assistant reale.
