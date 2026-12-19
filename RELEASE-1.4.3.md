# Serit Rifiuti 1.4.3

Correzione del form **Configura → Conferma bidone**: il promemoria
*Promemoria bidone fuori (sera prima)* sembrava non restare
selezionato.

## Causa

Accendendo un promemoria bidone senza aver scelto destinatari, la
validazione respingeva il salvataggio (`bin_targets_required`), ma il
form veniva ripresentato con i valori salvati invece che con quelli
appena inseriti: il toggle tornava spento e si perdevano anche le
altre modifiche del form.

## Correzione

- In caso di errore di validazione, i form **Conferma bidone** e
  **Notifica serale** (opzioni e configurazione iniziale) vengono
  ripresentati con i valori appena inseriti: toggle, orari,
  destinatari e tipi con bidone restano come scelti, così basta
  aggiungere un destinatario e salvare.
- Nessun cambiamento a valori salvati, default o logica promemoria:
  promemoria sempre disattivati e senza destinatari di default.

Test: regressione sul valore form appena inserito, suite
conferma/eventi/ICS, `tests/test_card.mjs`, `node --check`,
`compileall` e JSON validi. `CARD_VERSION` allineata a 1.4.3.
