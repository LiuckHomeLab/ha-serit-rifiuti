# Serit Rifiuti v1.4.4

## Conferma fuori e rientro separate per tipo

- Nuove opzioni indipendenti **Tipi da confermare fuori** e **Tipi da confermare rientro (giorno dopo)**.
- Default fuori: tutti i tipi, inclusi sacchetti e fasci. Default rientro: secco, umido e vetro.
- Un tipo solo-fuori non genera stato, pulsante o promemoria di rientro e si azzera il giorno dopo: se si mette fuori un sacchetto, non c'è nulla da ritirare.
- Card e promemoria distinguono “Da portare fuori / Fuori confermato” da “Bidone fuori · da rientrare”.
- Nuovi attributi sensore `tipi_fuori`, `tipi_rientro`, `rifiuti_fuori`, `rifiuti_rientro` e prossime raccolte separate; attributi legacy mantenuti.
- Migrazione: la vecchia lista unica `bin_types` vale per entrambe le direzioni finché non si salvano le nuove opzioni.

Esempio di configurazione: fuori tutti i tipi, rientro solo umido; promemoria fuori attivo, promemoria rientro spento.
