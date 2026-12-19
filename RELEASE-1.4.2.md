# Serit Rifiuti 1.4.2

Conferma bidone configurabile per tipo di rifiuto: non tutti i tipi
richiedono un bidone da portare fuori e rientrare.

## Tipi con bidone

- Nuova opzione in **Configura → Conferma bidone**: *Tipi con bidone
  da confermare*, selezione multipla tra secco, umido, carta,
  plastica, lattine, vetro e verde.
- Default sensato: **secco, umido e vetro**. Carta, plastica,
  lattine e verde sono esclusi finché non vengono selezionati; la
  selezione si può ridurre a un solo tipo o svuotare del tutto
  (nessuna conferma), e la scelta svuotata resta salvata.
- Sensore bidone, pulsanti, servizi e promemoria fuori/rientro si
  attivano solo per i tipi selezionati: un giorno di sola
  plastica/carta non mostra chip né pulsanti e non invia promemoria
  bidone. Nei giorni misti la raccolta resta elencata per intero e
  la chip nomina il tipo con bidone (es. *Bidone 🍌 Umido da
  confermare fuori*); i promemoria citano solo i tipi con bidone.
- Nuovi attributi `rifiuti_bidone`, `tipi_bidone` e
  `prossima_rifiuti_bidone` su `sensor.bidone_raccolta`.
- Notifica serale generale, calendario ed export ICS invariati per
  tutti i tipi. Promemoria bidone sempre disattivati e senza
  destinatari di default.

Test: logica conferma con filtro per tipo (solo umido, selezione
vuota, default, giorni misti, promemoria fuori/rientro), suite
esistente eventi/ICS, `tests/test_card.mjs`, `node --check`,
`compileall` e JSON validi. `CARD_VERSION` allineata a 1.4.2.
