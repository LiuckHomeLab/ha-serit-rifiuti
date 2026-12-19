# Serit Rifiuti 1.3.6

Calendario e promemoria serale erano già presenti; questa versione li
rende completi e più comodi da configurare:

- **Calendario `calendar.raccolta_rifiuti`**: la descrizione di ogni
  evento ora elenca i tipi di rifiuto da portare fuori (con icone) e
  comune/zona, non solo il nome del dispositivo. Corretti i confini
  dell'intervallo eventi (fine a mezzanotte esclusiva) e limitata la
  generazione a 400 giorni per richiesta.
- **Orario promemoria configurabile dalle opzioni senza riscaricare il
  PDF**: *Configura* ora apre un menu — *Notifica serale (orario e
  destinatari)* oppure *Calendario e zona*. Cambiando solo orario o
  destinatari, calendario, comune, zona e URL PDF correnti restano
  invariati (anche se l'URL era stato svuotato per la ricerca
  automatica). Predefinito invariato: **20:00**, destinatari senza
  alcun default personale.
- Orario salvato in forma canonica `HH:MM:SS`; un valore non valido in
  configurazione ricade sul predefinito 20:00 con avviso nei log.
- Campi svuotati nelle opzioni (destinatari, URL PDF, notifica
  disattivata) restano svuotati e non riemergono dai dati originali.
- Entity id allineati con `_attr_suggested_object_id` su calendario,
  sensori e pulsante (id invariati: `calendar.raccolta_rifiuti`,
  `sensor.rifiuti_oggi/domani`, `sensor.prossima_raccolta_rifiuti`,
  `button.rifiuti_invia_notifica`).

Card Lovelace invariata (solo `CARD_VERSION` allineata alla versione).
