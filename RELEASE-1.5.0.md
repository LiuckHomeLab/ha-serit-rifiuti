# Gespa Rifiuti (ex Serit) 1.5.0

Serit è diventata **Gespa S.p.A.** dal 1° giugno 2026 e i calendari
2027 usano un **nuovo template PDF**. Questa versione si adatta senza
rompere le installazioni esistenti.

## Cosa cambia

- **Nome visualizzato**: "Gespa Rifiuti (ex Serit)" in integrazione,
  card, produttore dispositivo ed export ICS.
- **Catalogo calendari**: letto prima dalla pagina ufficiale Gespa
  (`gespaspa.it/it/page/calendari`, struttura `<details>/<summary>`)
  con fallback alla vecchia pagina Serit; i due cataloghi vengono
  uniti senza duplicati e vince sempre l'anno più recente.
- **Matching tollerante** dell'etichetta salvata in configurazione
  (punteggiatura, accenti e wording cambiati), senza mai indovinare
  tra comuni o zone diverse.
- **Parser nuovo template Gespa 2027**: riconosciuto dalla struttura
  (titolo "MESE ANNO", righe numero+giorno, raccolte al centro),
  verificato sul calendario 2027 reale di Dolcè pubblicato dal comune
  (365 giorni, 219 con raccolta). Logo, nome e contatti cambiati non
  influiscono. Restano supportati il template Serit 2026 e il formato
  Valeggio.
- **Validazione prima di sostituire la cache**: anno completo, zona
  configurata presente e numero plausibile di raccolte. Se un futuro
  PDF non viene riconosciuto, viene creata una segnalazione in
  **Repairs** e continua a essere usato l'ultimo calendario valido:
  il calendario precedente non si perde.

## Compatibilità

Domain (`serit_rifiuti`), entity_id, unique_id, servizi
(`serit_rifiuti.*`), tipo card (`custom:serit-rifiuti-card`),
endpoint ICS, chiavi di configurazione e cache **non cambiano**:
nessuna riconfigurazione necessaria.

Nota: al 19 dicembre 2026 i PDF 2027 di Mozzecane e Valeggio non sono
ancora pubblicati online (le pagine ufficiali elencano ancora i
calendari 2026); quando usciranno verranno scaricati automaticamente.
