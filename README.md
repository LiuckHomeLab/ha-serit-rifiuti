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

> Comune verificato: **Mozzecane, Zona A e Zona B** (calendario 2026).
> Gli altri comuni Serit usano lo stesso modello grafico: indicando
> manualmente l'URL del loro PDF potrebbe funzionare, ma non è testato.

## Entità create

| Entità | Descrizione |
|---|---|
| `sensor.rifiuti_oggi` | Numero di tipi raccolti oggi; attributo `rifiuti` con la lista (es. `["secco", "umido"]`) |
| `sensor.rifiuti_domani` | Come sopra, per domani — pensato per la notifica serale "porta fuori" |
| `sensor.prossima_raccolta_rifiuti` | Data della prossima raccolta, con attributi `rifiuti` e `giorni` |
| `calendar.raccolta_rifiuti` | Un evento giornaliero per ogni giorno di raccolta |
| `button.rifiuti_invia_notifica` | Invia subito la notifica per domani (prova) |

I tipi di rifiuto sono esposti in minuscolo: `secco`, `umido`, `carta`,
`plastica` (plastica e lattine sono un'unica raccolta), `verde`, `vetro`.

## Installazione

### HACS (repository personalizzato)

1. In HACS → menu ⋮ → **Repository personalizzati** → aggiungi l'URL di
   questo repository, categoria **Integrazione**.
2. Installa **Serit Rifiuti** e riavvia Home Assistant.

### Manuale

1. Copia la cartella `custom_components/serit_rifiuti` nella cartella
   `custom_components` della tua configurazione Home Assistant.
2. Riavvia Home Assistant.

## Configurazione

Impostazioni → Dispositivi e servizi → **Aggiungi integrazione** →
**Serit Rifiuti**:

- **Zona di raccolta**: Zona A (Mozzecane e Quistello) o Zona B
  (San Zeno, Tormine, Grezzano, zona industriale).
- **URL PDF calendario** (opzionale): lascia vuoto per la ricerca
  automatica del PDF dell'anno corrente sul sito Serit. Compilalo solo
  se vuoi forzare un PDF specifico.

Al salvataggio l'integrazione scarica e verifica subito il PDF: se non è
leggibile, la configurazione viene rifiutata con un errore chiaro.

### Notifica serale integrata

Nel secondo passo della configurazione (e poi in qualsiasi momento da
**Configura** sull'integrazione) puoi attivare la notifica serale:

- **Orario di invio** (predefinito 20:00);
- **Destinatari**: una o più entità `notify.*` (es. i telefoni con
  l'app Home Assistant);
- **Avvisa anche se domani non c'è ritiro**: se disattivato, la
  notifica parte solo le sere prima di una raccolta.

Il messaggio è del tipo *"Stasera porta fuori: 🗑️ Secco 🍌 Umido"*.
Con il pulsante `button.rifiuti_invia_notifica` puoi provarla subito.

## Come funziona

- Ogni 12 ore l'integrazione controlla la pagina calendari di Serit,
  scarica il PDF più recente del comune e lo interpreta in base alla
  posizione del testo (colonna Zona A / Zona B per ogni giorno).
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

- Il parser è tarato sul layout del calendario Serit (2 pagine per mese,
  colonne Zona A/B). Se il layout cambia, serve un aggiornamento
  dell'integrazione: la validazione interna lo rileva e lo segnala.
- La raccolta ingombranti su prenotazione non è inclusa.
- Progetto non ufficiale, non affiliato a Serit o al Comune di Mozzecane.
  In caso di dubbio fa fede il calendario cartaceo/PDF ufficiale.
