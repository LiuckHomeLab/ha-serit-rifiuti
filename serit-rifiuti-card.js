// Serit Rifiuti Card — card Lovelace inclusa nell'integrazione Serit Rifiuti.
// Mostra cosa portare fuori stasera per la raccolta di domani.
//
// Configurazione:
//   type: custom:serit-rifiuti-card
//   entity: sensor.rifiuti_domani            # opzionale
//   entity_next: sensor.prossima_raccolta_rifiuti  # opzionale
//   title: Raccolta differenziata            # opzionale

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
    return { entity: "sensor.rifiuti_domani" };
  }

  setConfig(config) {
    this._config = {
      entity: "sensor.rifiuti_domani",
      entity_next: "sensor.prossima_raccolta_rifiuti",
      title: "Raccolta differenziata",
      ...config,
    };
    this._lastRender = "";
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 2;
  }

  _render() {
    if (!this._hass || !this._config.entity) return;
    const stateObj = this._hass.states[this._config.entity];
    const nextObj = this._config.entity_next
      ? this._hass.states[this._config.entity_next]
      : null;

    let main;
    let active = false;
    if (!stateObj) {
      main = `Entità non trovata: ${this._config.entity}`;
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
        ha-card { padding: 12px 16px; }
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
