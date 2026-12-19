<p align="center">
  <img src="brand/logo.png" alt="Serit Rifiuti" width="520">
</p>

# Serit Rifiuti — integrazione Home Assistant

Calendario della raccolta rifiuti porta a porta per i comuni serviti da
**Serit** (Consorzio Verona Due), letto automaticamente dal **PDF ufficiale**
pubblicato su [serit.info/calendari](https://www.serit.info/calendari/).

Niente più eventi inseriti a mano in un calendario: l'integrazione scarica
il PDF dell'anno corrente, lo interpreta e crea sensori e calendario con
le raccolte della tua zona — **inclusi spostamenti festivi e potenziamenti
stagionali**, perché legge le date reali stampate sul calendario, non uno
schema settimanale approssimato.

> **Tutti i comuni serviti da Serit** sono supportati: l'elenco dei
> calendari viene letto dal sito Serit in configurazione, incluso
> **Valeggio sul Mincio**, il cui PDF ha un layout diverso (13 pagine,
> una per mese) gestito da un parser dedicato.

## Entità create

| Entità | Descrizione |
|---|---|
| `sensor.rifiuti_oggi` | Numero di tipi raccolti oggi; attributo `rifiuti` con la lista (es. `["secco", "umido"]`) |
| `sensor.rifiuti_domani` | Come sopra, per domani — pensato per la notifica serale "porta fuori" |
| `sensor.prossima_raccolta_rifiuti` | Data della prossima raccolta (da domani in poi), con attributi `rifiuti` e `giorni` |
| `calendar.raccolta_rifiuti` | Un evento giornaliero per ogni giorno di raccolta: titolo con i tipi (es. *Plastica + Carta*), descrizione con tipi da portare fuori e comune/zona |
| `button.rifiuti_invia_notifica` | Invia subito la notifica per domani (prova) |

I tipi di rifiuto sono esposti in minuscolo: `secco`, `umido`, `carta`,
`plastica` (plastica e lattine sono un'unica raccolta), `verde`, `vetro`.

## Installazione

### Marketplace (repository personalizzato)

Su Home Assistant 2026.11 o successivo (HACS e' diventato Marketplace):

1. Impostazioni → **Marketplace** → **Aggiungi da link** → inserisci
   `LiuckHomeLab/ha-serit-rifiuti` e conferma (serve collegare GitHub).
2. Installa **Serit Rifiuti** e riavvia Home Assistant.

Su versioni precedenti, con HACS: menu ⋮ → **Repository personalizzati**
→ aggiungi l'URL di questo repository, categoria **Integrazione**.

### Manuale

1. Copia la cartella `custom_components/serit_rifiuti` nella cartella
   `custom_components` della tua configurazione Home Assistant.
2. Riavvia Home Assistant.

## Configurazione

Impostazioni → Dispositivi e servizi → **Aggiungi integrazione** →
**Serit Rifiuti**:

- **Calendario**: scegli il tuo comune (e la zona, se il comune ha
  calendari separati per zona) dall'elenco letto dal sito Serit.
- **Zona**: se il calendario scelto contiene due zone in un unico PDF
  (es. Mozzecane Zona A/B, San Bonifacio Zona Blu/Rossa), l'integrazione
  ti chiede quale e' la tua.
- **URL PDF calendario** (opzionale): lascia vuoto per la ricerca
  automatica del PDF dell'anno corrente sul sito Serit. Compilalo solo
  se vuoi forzare un PDF specifico.

Al salvataggio l'integrazione scarica e verifica subito il PDF: se non è
leggibile, la configurazione viene rifiutata con un errore chiaro.

### Notifica serale integrata

Nel secondo passo della configurazione (e poi in qualsiasi momento da
**Configura → Notifica serale** sull'integrazione, senza dover
riselezionare calendario e zona) puoi attivare la notifica serale:

- **Orario di invio** configurabile (predefinito 20:00, invariato per
  chi già usa l'integrazione);
- **Destinatari**: una o più entità `notify.*` (es. i telefoni con
  l'app Home Assistant);
- **Avvisa anche se domani non c'è ritiro**: se disattivato, la
  notifica parte solo le sere prima di una raccolta.

Il messaggio è del tipo *"Stasera porta fuori: 🗑️ Secco 🍌 Umido"*.
Con il pulsante `button.rifiuti_invia_notifica` puoi provarla subito.

## Come funziona

- Ogni 12 ore l'integrazione controlla la pagina calendari di Serit,
  scarica il PDF più recente del calendario scelto e lo interpreta in
  base alla posizione del testo, rilevando automaticamente le colonne
  zona stampate sul PDF (Zona A/B, Blu/Rossa, o zona unica).
- Il risultato viene **validato** confrontando il nome del giorno
  stampato con il calendario reale: se Serit cambia il layout del PDF,
  l'integrazione segnala l'errore invece di mostrare date sbagliate.
- I dati parsati sono salvati in cache: a cavallo d'anno, quando esce
  il nuovo calendario, i giorni residui dell'anno vecchio restano
  disponibili, e senza connessione le entità continuano a funzionare
  con gli ultimi dati noti.

## Card Lovelace inclusa

L'integrazione registra automaticamente la card **Serit Rifiuti**,
disponibile nel selettore card di Lovelace. Mostra cosa portare fuori
stasera e, quando diversa da domani, la prossima raccolta:

```yaml
type: custom:serit-rifiuti-card
# entity: sensor.rifiuti_domani                 # opzionale
# entity_next: sensor.prossima_raccolta_rifiuti # opzionale
# title: Raccolta differenziata                 # opzionale
```

## Esempio: notifica con automazione (alternativa)

```yaml
automation:
  - alias: "Promemoria rifiuti domani"
    trigger:
      - trigger: time
        at: "20:00:00"
    condition:
      - condition: numeric_state
        entity_id: sensor.rifiuti_domani
        above: 0
    action:
      - action: notify.mobile_app_telefono
        data:
          title: "♻️ Raccolta differenziata"
          message: >
            {% set icone = {"plastica":"🧴","carta":"📄","vetro":"🍾",
                            "umido":"🍌","verde":"🌿","secco":"🗑️"} %}
            Stasera porta fuori:
            {% for r in state_attr('sensor.rifiuti_domani','rifiuti') %}
            {{ icone.get(r, '🗑️') }} {{ r | capitalize }}
            {% endfor %}
```

## Limitazioni

- Il parser è tarato sui layout del calendario Serit (2 pagine per mese,
  una o due colonne zona; Valeggio sul Mincio: 1 pagina per mese). Se il
  layout cambia, serve un aggiornamento dell'integrazione: la
  validazione interna lo rileva e lo segnala.
- La raccolta ingombranti su prenotazione non è inclusa.
- Progetto non ufficiale, non affiliato a Serit o ai comuni serviti.
  In caso di dubbio fa fede il calendario cartaceo/PDF ufficiale.
