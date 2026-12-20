/* PromInc Live TV Launcher card - bundled with the integration. */
class PromIncLiveTVLauncherCard extends HTMLElement {
  connectedCallback() {
    if (!this._refreshTimer) this._refreshTimer = setInterval(() => this.render(), 30000);
  }
  disconnectedCallback() {
    if (this._refreshTimer) clearInterval(this._refreshTimer);
    this._refreshTimer = null;
  }
  setConfig(config) {
    if (!config.entity) throw new Error("Set the Live TV Programs sensor in entity.");
    this._expandedDescriptions = this._expandedDescriptions || new Set();
    this.config = {
      title: "Live TV",
      entity: config.entity,
      media_player: config.media_player || "",
      rule_ids: config.rule_ids || [],
      labels: config.labels || [],
      show_live: config.show_live !== false,
      show_upcoming: config.show_upcoming !== false,
      ...config
    };
  }
  set hass(hass) { this._hass = hass; this.render(); }
  getCardSize() { return 4; }
  static getConfigElement() { return document.createElement("prominc-live-tv-launcher-editor"); }
  static getStubConfig() { return {entity: "", media_player: "", title: "Live TV"}; }
  async _tune(program) {
    if (!this.config.media_player) {
      this.dispatchEvent(new CustomEvent("hass-notification", {bubbles:true, composed:true,
        detail:{message:"Choose a target media player in the card settings."}}));
      return;
    }
    const channel = program.channel_number || program.channel_id;
    if (!channel) return;
    await this._hass.callService("prominc_live_tv_launcher", "tune_channel", {
      entity_id: this.config.media_player, channel: String(channel)
    });
  }
  render() {
    if (!this._hass || !this.config) return;
    const state = this._hass.states[this.config.entity];
    const programs = state?.attributes?.programs || [];
    const now = Date.now();
    const isLive = p => {
      const startsAt = new Date(p.start).getTime();
      const endsAt = new Date(p.end || p.stop).getTime();
      return Number.isFinite(startsAt) && Number.isFinite(endsAt) &&
        startsAt <= now && now < endsAt;
    };
    const filtered = programs.filter(p => {
      const ruleMatch = !this.config.rule_ids.length ||
        (p.matched_rule_ids || []).some(id => this.config.rule_ids.includes(id));
      const labelMatch = !this.config.labels.length ||
        (p.labels || []).some(id => this.config.labels.includes(id));
      const live = isLive(p);
      const endsAt = new Date(p.end || p.stop).getTime();
      // Expired programs should leave the card once their scheduled end time passes.
      // Keep entries with a missing/unparseable end time rather than silently hiding
      // potentially valid guide data.
      const notExpired = !Number.isFinite(endsAt) || endsAt > now;
      return notExpired && ruleMatch && labelMatch &&
        (live ? this.config.show_live : this.config.show_upcoming);
    });
    const esc = s => String(s ?? "").replace(/[&<>"']/g, c =>
      ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
    const relative = iso => {
      const ms = new Date(iso).getTime() - Date.now();
      if (ms <= 0) return "On now";
      const mins = Math.ceil(ms / 60000);
      if (mins < 60) return `In ${mins} min`;
      const hrs = Math.floor(mins / 60), rem = mins % 60;
      return `In ${hrs}h ${rem}m`;
    };
    const player = this._hass.states[this.config.media_player];
    const playerName = player?.attributes?.friendly_name || this.config.media_player || "No TV selected";
    const watchWindowMs = 10 * 60 * 1000;
    this.innerHTML = `<ha-card><div class="card-header">${esc(this.config.title)}
        <div class="target"><ha-icon icon="mdi:television"></ha-icon><span>${esc(playerName)}</span></div>
      </div>
      <div class="content">${filtered.length ? filtered.map((p,i) => {
        const live = isLive(p);
        const startsAt = new Date(p.start).getTime();
        const canWatch = live || (Number.isFinite(startsAt) && startsAt - now <= watchWindowMs && startsAt > now);
        const description = String(p.description || "").trim();
        const expanded = this._expandedDescriptions.has(String(p.id || `${p.title}|${p.start}`));
        const descriptionKey = esc(String(p.id || `${p.title}|${p.start}`));
        const shortDescription = description.length > 100 ? `${description.slice(0, 100).trimEnd()}…` : description;
        return `<article class="program ${live ? "is-live" : ""}">
          <div class="program-info">
            <div class="row"><strong>${esc(p.title)}</strong>
              ${live ? '<span class="status live"><ha-icon icon="mdi:circle"></ha-icon> ON NOW</span>' : ''}</div>
            <div class="meta"><ha-icon icon="mdi:television"></ha-icon><span>${esc(p.channel_name)}${p.channel_number ? " · Ch " + esc(p.channel_number) : ""}</span></div>
            <div class="meta"><ha-icon icon="mdi:clock-outline"></ha-icon><span>${new Date(p.start).toLocaleString([], {weekday:"short", month:"short", day:"numeric", hour:"numeric", minute:"2-digit"})}</span></div>
            ${description ? `<div class="description">${esc(expanded ? description : shortDescription)}${description.length > 100 ? ` <button class="expand-description" data-description="${descriptionKey}" type="button">${expanded ? "Show less" : "Show more"}</button>` : ""}</div>` : ""}
          </div>
          <div class="action-area">
            ${live ? `<button class="watch-button" data-index="${i}" type="button">
              <ha-icon icon="mdi:play-circle"></ha-icon><span>Watch Now</span>
            </button>` : (Number.isFinite(startsAt) && startsAt - now > watchWindowMs ?
              `<div class="countdown-only"><ha-icon icon="mdi:clock-outline"></ha-icon><span>${esc(relative(p.start))}</span></div>` :
              `<button class="watch-button" data-index="${i}" type="button">
                <ha-icon icon="mdi:play-circle"></ha-icon><span>Watch Now</span>
              </button><span class="action-note"><ha-icon icon="mdi:clock-outline"></ha-icon><span>${esc(relative(p.start))}</span></span>`)}
          </div>
        </article>`;
      }).join("") : `<div class="empty">No matching programs in the current guide window.</div>`}
      </div></ha-card>
      <style>
        .card-header{padding:16px;font-size:24px;line-height:1.3}
        .target{display:flex;align-items:center;gap:5px;margin-top:4px;font-size:12px;line-height:1.4;color:var(--secondary-text-color);font-weight:400}
        .target ha-icon{--mdc-icon-size:15px}
        .content{padding:0 16px 16px;display:grid;gap:10px}
        .program{display:grid;grid-template-columns:minmax(0,2fr) minmax(112px,1fr);align-items:center;gap:14px;
          color:var(--primary-text-color);background:var(--card-background-color);border:1px solid var(--divider-color);border-radius:10px;padding:12px}
        .program.is-live{background:color-mix(in srgb, var(--success-color, #2e9d62) 10%, var(--card-background-color));
          border-color:color-mix(in srgb, var(--success-color, #2e9d62) 28%, var(--divider-color))}
        .program-info{min-width:0}.row{display:flex;align-items:flex-start;justify-content:space-between;gap:10px}
        .row strong{overflow-wrap:anywhere}.status{display:inline-flex;align-items:center;gap:4px;font-size:11px;white-space:nowrap;color:var(--secondary-text-color)}
        .status ha-icon{--mdc-icon-size:13px}.status.live{color:var(--success-color,#2e9d62);font-weight:700}.status.live ha-icon{color:var(--error-color,#db4437)}
        .meta{display:flex;align-items:center;gap:5px;font-size:12px;color:var(--secondary-text-color);margin-top:7px}.meta ha-icon{--mdc-icon-size:14px}
        .description{font-size:13px;line-height:1.4;margin-top:9px;overflow-wrap:anywhere}
        .expand-description{border:0;background:none;color:var(--primary-color);font:inherit;font-weight:600;padding:0 0 0 4px;cursor:pointer}
        .action-area{display:flex;flex-direction:column;align-items:stretch;justify-content:center;gap:7px;min-width:0}
        .watch-button{display:flex;align-items:center;justify-content:center;gap:7px;min-height:44px;padding:9px 10px;border:0;border-radius:8px;
          background:var(--primary-color);color:var(--text-primary-color,white);font:inherit;font-size:14px;font-weight:700;cursor:pointer}
        .watch-button ha-icon{--mdc-icon-size:20px}.watch-button:disabled{background:var(--disabled-color,var(--divider-color));color:var(--secondary-text-color);cursor:not-allowed;opacity:.72}
        .action-note{display:flex;align-items:center;justify-content:center;gap:4px;text-align:center;font-size:11px;color:var(--secondary-text-color)}.action-note ha-icon{--mdc-icon-size:14px}
        .countdown-only{display:flex;align-items:center;justify-content:center;gap:6px;color:var(--secondary-text-color);font-size:13px;text-align:center}
        .countdown-only ha-icon{--mdc-icon-size:16px}
        .empty{padding:8px 0;color:var(--secondary-text-color)}
        @media (max-width:520px){.program{grid-template-columns:minmax(0,1fr);gap:12px}.action-area{width:100%}.watch-button{width:100%}.row{flex-wrap:wrap}}
      </style>`;
    this.querySelectorAll(".watch-button:not(:disabled)").forEach(el => el.addEventListener("click", () =>
      this._tune(filtered[Number(el.dataset.index)])));
    this.querySelectorAll(".expand-description").forEach(el => el.addEventListener("click", () => {
      const key = el.dataset.description;
      if (this._expandedDescriptions.has(key)) this._expandedDescriptions.delete(key);
      else this._expandedDescriptions.add(key);
      this.render();
    }));
  }
}
customElements.define("prominc-live-tv-launcher", PromIncLiveTVLauncherCard);

class PromIncLiveTVLauncherEditor extends HTMLElement {
  setConfig(config) { this._config = config || {}; }
  set hass(hass) { this._hass = hass; this.render(); }

  async render() {
    if (!this._hass || this._rendered) return;
    this._rendered = true;
    const entities = Object.keys(this._hass.states).filter(id =>
      id.startsWith("sensor.") && id.includes("live_tv_programs"));
    const players = Object.keys(this._hass.states).filter(id => id.startsWith("media_player."));
    let labels = [];
    try {
      labels = await this._hass.callWS({type: "config/label_registry/list"});
    } catch (err) {
      console.warn("PromInc Live TV Launcher: unable to load Home Assistant labels", err);
    }
    this._labels = Array.isArray(labels) ? labels : [];
    this.innerHTML = `<div class="form">
      <label>Programs sensor<select id="entity"><option value="">Choose sensor</option>
      ${entities.map(e=>`<option value="${e}">${e}</option>`).join("")}</select></label>
      <label>Target media player<select id="player"><option value="">Choose TV / player</option>
      ${players.map(e=>`<option value="${e}">${e}</option>`).join("")}</select></label>
      <label>Card title<input id="title" type="text"></label>
      <fieldset><legend>Program rules</legend><div id="rule-options" class="options"></div>
      <p>Select the rules whose programs this card should show. Leave all unchecked to show every matched program.</p></fieldset>
      <fieldset><legend>Home Assistant labels</legend><div id="label-options" class="options"></div>
      <p>Select labels to narrow the programs further. Leave all unchecked to ignore labels.</p></fieldset>
      </div><style>
        .form{display:grid;gap:12px}label{display:grid;gap:5px}
        input,select{padding:8px;background:var(--card-background-color);color:var(--primary-text-color);border:1px solid var(--divider-color);border-radius:6px;min-height:38px}
        fieldset{border:1px solid var(--divider-color);border-radius:8px;padding:10px;min-width:0}
        legend{padding:0 5px;font-weight:500}.options{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px}
        .option{display:flex;align-items:center;gap:8px;padding:5px}.option input{min-height:auto}
        p{font-size:12px;color:var(--secondary-text-color);margin:8px 0 0}
        .muted{font-size:13px;color:var(--secondary-text-color);padding:5px}
      </style>`;
    this.querySelector("#entity").value = this._config.entity || "";
    this.querySelector("#player").value = this._config.media_player || "";
    this.querySelector("#title").value = this._config.title || "Live TV";
    this.querySelector("#entity").addEventListener("change", () => { this._renderFilters(); this._fire(); });
    this.querySelector("#player").addEventListener("change", () => this._fire());
    this.querySelector("#title").addEventListener("input", () => this._fire());
    this._renderFilters();
  }

  _renderFilters() {
    if (!this._hass || !this._rendered) return;
    const entity = this.querySelector("#entity").value;
    const state = this._hass.states[entity];
    const rules = state?.attributes?.rules || [];
    const ruleBox = this.querySelector("#rule-options");
    const labelBox = this.querySelector("#label-options");
    const selectedRules = new Set(this._config.rule_ids || []);
    const selectedLabels = new Set(this._config.labels || []);
    const esc = value => String(value ?? "").replace(/[&<>"']/g, c =>
      ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
    ruleBox.innerHTML = rules.length ? rules.map(rule => `
      <label class="option"><input type="checkbox" data-filter="rule" value="${esc(rule.id)}" ${selectedRules.has(rule.id) ? "checked" : ""}>
      <span>${esc(rule.name || rule.id)}</span></label>`).join("") : `<div class="muted">Select a programs sensor with configured rules to choose filters.</div>`;
    const ruleLabelIds = [...new Set(rules.flatMap(rule => Array.isArray(rule.labels) ? rule.labels : []))];
    const registryLabels = this._labels.map(label => ({id: label.label_id, name: label.name}));
    const labelMap = new Map(registryLabels.map(label => [label.id, label.name]));
    const availableLabels = registryLabels.length ? registryLabels : ruleLabelIds.map(id => ({id, name:id}));
    labelBox.innerHTML = availableLabels.length ? availableLabels.map(label => `
      <label class="option"><input type="checkbox" data-filter="label" value="${esc(label.id)}" ${selectedLabels.has(label.id) ? "checked" : ""}>
      <span>${esc(label.name)}</span></label>`).join("") : `<div class="muted">No Home Assistant labels available.</div>`;
    this.querySelectorAll('input[data-filter]').forEach(input => input.addEventListener("change", () => this._fire()));
  }

  _fire() {
    const selected = kind => [...this.querySelectorAll(`input[data-filter="${kind}"]:checked`)].map(input => input.value);
    const config = {
      type: "custom:prominc-live-tv-launcher",
      entity: this.querySelector("#entity").value,
      media_player: this.querySelector("#player").value,
      title: this.querySelector("#title").value,
      rule_ids: selected("rule"),
      labels: selected("label"),
    };
    this._config = config;
    this.dispatchEvent(new CustomEvent("config-changed", {bubbles:true, composed:true, detail:{config}}));
  }
}
customElements.define("prominc-live-tv-launcher-editor", PromIncLiveTVLauncherEditor);

window.customCards = window.customCards || [];
window.customCards.push({type:"prominc-live-tv-launcher", name:"PromInc Live TV Launcher", description:"Program guide buttons for Home Assistant media players."});
