# Serit Rifiuti 1.4.1

Conferma bidone fuori/rientrato integrata nella card Lovelace inclusa
(render approvato il 19/12/2026). Backend invariato rispetto a 1.4.0:
sensori, pulsanti, servizi, export ICS e promemoria restano gli stessi,
promemoria sempre disattivati e senza destinatari di default.

## Card Serit Rifiuti

- Chip di stato bidone sotto la raccolta, con gli stessi colori del
  render approvato: **Bidone da confermare fuori** (avviso),
  **Bidone fuori dalle HH:MM** (verde, ora di conferma da
  `fuori_il`), **Bidone rientrato** (neutra). La riga principale segue
  la raccolta corrente: *Stasera porta fuori* la sera prima, *Oggi
  raccolta* il giorno del ritiro, *Domani raccolta* se già confermato
  fuori la sera prima. Prossima raccolta sempre mostrata quando
  diversa da domani.
- Pulsanti nella card: *Segna fuori* quando è da confermare;
  *Segna rientrato* e *Annulla* quando è fuori; nessun pulsante a
  ciclo rientrato o senza raccolta. Doppio tocco bloccato finché lo
  stato non si aggiorna.
- Premono i pulsanti `button.bidone_segna_fuori` /
  `button.bidone_segna_rientrato` / `button.bidone_annulla_conferma`
  della stessa configurazione (riconosciuti anche con prefisso
  dispositivo, come i sensori); se i pulsanti mancano o sono
  `unavailable`, la card chiama i servizi
  `serit_rifiuti.segna_bidone_fuori` / `segna_bidone_rientrato` /
  `annulla_conferma_bidone`.
- Degrado pulito: senza `sensor.bidone_raccolta` (o se `unavailable` /
  `unknown`) la card mostra solo la raccolta come prima, senza chip
  né pulsanti. Nuove opzioni card facoltative: `entity_bidone`,
  `button_fuori`, `button_rientrato`, `button_annulla` e
  `show_bidone: false` per nascondere chip e pulsanti.
- Card separata come sempre, angoli `border-radius: 24px` invariati;
  `CARD_VERSION` allineata alla versione (1.4.1) per la cache del
  telefono.

Test: logica pura ICS/conferma/promemoria esistente più
`tests/test_card.mjs` (stati da confermare/fuori/rientrato/nessuna,
sensore assente o unavailable, fallback ai servizi, prefisso
dispositivo, `show_bidone: false`), `node --check`, `compileall` e
JSON validi. Card non ancora provata dentro Home Assistant reale.
