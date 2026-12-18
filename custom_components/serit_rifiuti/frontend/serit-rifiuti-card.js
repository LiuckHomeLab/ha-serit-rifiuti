// Serit Rifiuti Card — card Lovelace inclusa nell'integrazione Serit Rifiuti.
// Mostra cosa portare fuori stasera per la raccolta di domani.
//
// Configurazione:
//   type: custom:serit-rifiuti-card
//   entity: sensor.rifiuti_domani            # opzionale
//   entity_next: sensor.prossima_raccolta_rifiuti  # opzionale
//   title: Raccolta differenziata            # opzionale
//
// Senza entity/entity_next la card usa i nomi predefiniti
// (sensor.rifiuti_domani, sensor.prossima_raccolta_rifiuti) e, se non
// esistono, cerca automaticamente i sensori dell'integrazione anche
// con prefisso dispositivo (es. sensor.raccolta_rifiuti_..._rifiuti_domani),
// come accade nelle nuove installazioni.

const ICONE = {
  plastica: "🧴",
  carta: "📄",
  vetro: "🍾",
  umido: "🍌",
  verde: "🌿",
  secco: "🗑️",
  lattine: "🥫",
};

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function elencoTipi(tipi) {
  return tipi
    .map((t) => `${ICONE[t] || "🗑️"} ${t.charAt(0).toUpperCase() + t.slice(1)}`)
    .join("  ");
}

class SeritRifiutiCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._lastRender = "";
  }

  static getStubConfig() {
    return {};
  }

  setConfig(config) {
    this._config = {
      title: "Raccolta differenziata",
      ...config,
    };
    this._lastRender = "";
    this._render();
  }

  // Risolve un sensore: prima quello configurato, poi il nome
  // predefinito, infine qualsiasi sensore con lo stesso suffisso
  // (nuove installazioni con prefisso dispositivo).
  _resolve(configured, defaultId, suffix) {
    const states = this._hass.states;
    if (configured && states[configured]) return states[configured];
    if (states[defaultId]) return states[defaultId];
    const found = Object.keys(states)
      .filter((id) => id.startsWith("sensor.") && id.endsWith(suffix))
      .sort();
    return found.length ? states[found[0]] : null;
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 2;
  }

  _render() {
    if (!this._hass) return;
    const stateObj = this._resolve(
      this._config.entity,
      "sensor.rifiuti_domani",
      "_rifiuti_domani"
    );
    const nextObj = this._resolve(
      this._config.entity_next,
      "sensor.prossima_raccolta_rifiuti",
      "_prossima_raccolta_rifiuti"
    );

    let main;
    let active = false;
    if (!stateObj) {
      main = `Sensore rifiuti non trovato${
        this._config.entity ? `: ${this._config.entity}` : ""
      }`;
    } else {
      const tipi = stateObj.attributes.rifiuti || [];
      if (Number(stateObj.state) > 0 && tipi.length) {
        active = true;
        main = `Stasera porta fuori: ${elencoTipi(tipi)}`;
      } else {
        main = "Domani non è previsto alcun ritiro 🎉";
      }
    }

    let sub = "";
    if (nextObj && nextObj.attributes.rifiuti && nextObj.state) {
      const domani = new Date();
      domani.setDate(domani.getDate() + 1);
      const domaniIso = domani.toISOString().slice(0, 10);
      if (nextObj.state !== domaniIso) {
        const data = new Date(`${nextObj.state}T00:00:00`);
        const dataFmt = data.toLocaleDateString("it-IT", {
          weekday: "short",
          day: "numeric",
          month: "short",
        });
        sub = `Prossima raccolta: ${dataFmt} · ${elencoTipi(
          nextObj.attributes.rifiuti
        )}`;
      }
    }

    const html = `
      <style>
        ha-card { padding: 12px 16px; border-radius: 24px; overflow: hidden; box-sizing: border-box; }
        .row { display: flex; align-items: center; gap: 14px; }
        .icon {
          --mdc-icon-size: 40px;
          color: ${active ? "var(--success-color, #4caf50)" : "var(--disabled-text-color, #9e9e9e)"};
          flex: 0 0 auto;
        }
        .texts { min-width: 0; }
        .title {
          font-size: 14px; font-weight: 700;
          color: var(--primary-text-color);
        }
        .main {
          font-size: 14px; color: var(--primary-text-color);
          white-space: normal; text-align: left;
        }
        .sub {
          font-size: 12px; color: var(--secondary-text-color);
          margin-top: 2px; white-space: normal;
        }
      </style>
      <ha-card>
        <div class="row">
          <ha-icon class="icon" icon="mdi:recycle"></ha-icon>
          <div class="texts">
            <div class="title">${escapeHtml(this._config.title)}</div>
            <div class="main">${escapeHtml(main)}</div>
            ${sub ? `<div class="sub">${escapeHtml(sub)}</div>` : ""}
          </div>
        </div>
      </ha-card>
    `;
    if (html !== this._lastRender) {
      this._lastRender = html;
      this.shadowRoot.innerHTML = html;
    }
  }
}

customElements.define("serit-rifiuti-card", SeritRifiutiCard);

window.customCards = window.customCards || [];
window.customCards.push({
  type: "serit-rifiuti-card",
  name: "Serit Rifiuti",
  description:
    "Cosa portare fuori stasera per la raccolta di domani (integrazione Serit Rifiuti).",
  preview: false,
});
