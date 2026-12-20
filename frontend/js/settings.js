/* AI Configuration page: provider, key, model, test, save, remove. */

let CATALOG = [];
let PRESETS = [];
let PURPOSES = [];
let SAVED = [];

async function loadSettings() {
  const host = document.getElementById("settings-body");
  try {
    const [catalog, saved, app] = await Promise.all([
      DN.api("/api/settings/ai/catalog"),
      DN.api("/api/settings/ai"),
      DN.api("/api/settings/app"),
    ]);
    CATALOG = catalog.providers;
    PRESETS = catalog.presets || [];
    PURPOSES = catalog.purposes || [];
    SAVED = saved.providers;
    renderSettings(app);
  } catch (error) {
    host.innerHTML = `<div class="card"><div class="alert err"><div>${DN.icon("alert")}</div><div>${DN.escapeHtml(error.message)}</div></div></div>`;
  }
}

function renderSettings(app) {
  const host = document.getElementById("settings-body");
  const current = SAVED.find((row) => row.purpose === "planning") || null;

  host.innerHTML = `
    <div class="grid" style="grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); align-items: start;">
      <div class="card">
        <div class="card-head">
          <h2>${DN.t("settings.ai")}</h2>
          <div class="spacer"></div>
          <span class="badge ${SAVED.length ? "ok" : "warn"}">${SAVED.length ? DN.t("settings.keyStored") : DN.t("settings.keyMissing")}</span>
        </div>
        <p class="small muted" style="margin-bottom:14px;">${DN.t("settings.aiHint")}</p>

        <div class="row">
          <div class="field grow">
            <label>${DN.t("settings.provider")}</label>
            <select class="select" id="ai-provider">
              ${CATALOG.map((item) => `<option value="${item.id}" ${current?.provider === item.id ? "selected" : ""}>${DN.escapeHtml(item.label)}</option>`).join("")}
            </select>
            <span class="help">${DN.t("settings.providerHelp")}</span>
          </div>
          <div class="field grow">
            <label>${DN.t("settings.purpose")}</label>
            <select class="select" id="ai-purpose">
              ${(PURPOSES.length ? PURPOSES : [{ id: "planning" }, { id: "vision" }]).map((item) =>
                `<option value="${item.id}" ${current?.purpose === item.id ? "selected" : ""}>${DN.t("purpose." + item.id)}</option>`).join("")}
            </select>
          </div>
        </div>

        <div class="field" style="margin-top:12px;">
          <label>${DN.t("settings.apikey")}</label>
          <input class="input" id="ai-key" type="password" autocomplete="off" spellcheck="false"
                 placeholder="${DN.t("settings.apikeyPlaceholder")}">
          <span class="help" id="ai-key-help">${DN.t("settings.apikeyKeep")}</span>
        </div>

        <div class="field" style="margin-top:12px;">
          <label>${DN.t("settings.model")}</label>
          <div class="row">
            <input class="input grow" id="ai-model" list="ai-model-list" placeholder="${DN.t("settings.modelPlaceholder")}"
                   value="${DN.escapeHtml(current?.model || "")}">
            <datalist id="ai-model-list"></datalist>
            <button class="btn btn-ghost" id="ai-load-models">${DN.t("settings.loadModels")}</button>
          </div>
        </div>

        <div class="field hidden" id="ai-base-wrap" style="margin-top:12px;">
          <label>${DN.t("settings.baseurl")}</label>
          <input class="input" id="ai-base" dir="ltr" placeholder="https://openrouter.ai/api/v1" value="${DN.escapeHtml(current?.base_url || "")}">
          <span class="help">${DN.t("settings.baseHelp")}</span>
          <div class="preset-chips" id="ai-presets"></div>
        </div>

        <div class="field hidden" id="ai-headers-wrap" style="margin-top:12px;">
          <label>${DN.t("settings.headers")} <span class="muted small">(${DN.t("common.optional")})</span></label>
          <textarea class="textarea" id="ai-headers" rows="2" dir="ltr" placeholder="X-Title: Wesam"></textarea>
          <span class="help">${DN.t("settings.headersHelp")}</span>
        </div>

        <div class="row" style="margin-top:16px;">
          <button class="btn btn-primary" id="ai-save">${DN.t("settings.save")}</button>
          <button class="btn" id="ai-test">${DN.t("settings.test")}</button>
          <button class="btn btn-danger" id="ai-remove">${DN.t("settings.remove")}</button>
        </div>
        <div id="ai-result" style="margin-top:14px;"></div>
      </div>

      <div style="display:flex; flex-direction:column; gap:16px;">
        <div class="card">
          <div class="card-head"><h2>${DN.t("settings.savedProviders")}</h2></div>
          <div id="saved-providers"></div>
        </div>
        <div class="card">
          <div class="card-head"><h2>${DN.t("settings.app")}</h2></div>
          <div class="list">
            ${row(DN.t("settings.storage"), app.storage_dir)}
            ${row(DN.t("settings.db"), app.database)}
            ${row(DN.t("settings.maxUpload"), `${app.max_upload_mb} MB`)}
            ${row(DN.t("settings.maxDuration"), `${app.max_video_minutes} min`)}
            ${row(DN.t("settings.allowed"), [...app.allowed_video, ...app.allowed_audio, ...app.allowed_image].join(" "))}
            ${row(DN.t("settings.whisper"), app.whisper_model)}
            ${row(DN.t("settings.appLanguage"), DN.lang === "ar" ? "العربية" : "English")}
          </div>
        </div>
      </div>
    </div>`;

  renderSaved();
  wireSettings();
}

function row(label, value) {
  return `<div class="list-row"><div class="meta"><strong>${DN.escapeHtml(label)}</strong>
    <span class="mono truncate" title="${DN.escapeHtml(value)}">${DN.escapeHtml(value)}</span></div></div>`;
}

function renderSaved() {
  const host = document.getElementById("saved-providers");
  if (!host) return;
  if (!SAVED.length) {
    host.innerHTML = `<div class="alert warn"><div>${DN.icon("alert")}</div><div>${DN.t("settings.noProviders")}</div></div>`;
    return;
  }
  host.innerHTML = SAVED.map((item) => `
    <div class="list-row">
      <div class="meta">
        <strong>${DN.escapeHtml(item.label)} <span class="badge">${DN.t("purpose." + item.purpose)}</span></strong>
        <span class="mono">${DN.escapeHtml(item.masked_key)} · ${DN.escapeHtml(item.model || "—")}</span>
        ${item.base_url ? `<span class="mono truncate" dir="ltr">${DN.escapeHtml(item.base_url)}</span>` : ""}
        ${item.has_headers ? `<span>${DN.t("settings.headersSaved")}: ${DN.escapeHtml((item.header_names || []).join(", "))}</span>` : ""}
        <span>${DN.t("settings.lastTest")}: ${item.last_test_at ? DN.fmtDate(item.last_test_at) : DN.t("settings.never")}
          ${item.last_test_ok === null ? "" : item.last_test_ok ? "✓" : "✗"}</span>
        ${item.last_test_message ? `<span dir="auto" style="white-space:normal" title="${DN.escapeHtml(item.last_test_message)}">${DN.escapeHtml(item.last_test_message)}</span>` : ""}
      </div>
      <div class="spacer"></div>
      <button class="btn btn-sm btn-danger" data-remove="${item.provider}" data-purpose="${item.purpose}">${DN.t("common.delete")}</button>
    </div>`).join("");
  host.querySelectorAll("[data-remove]").forEach((button) => {
    button.addEventListener("click", () => removeProvider(button.dataset.remove, button.dataset.purpose));
  });
}

function wireSettings() {
  const providerSelect = document.getElementById("ai-provider");
  const baseWrap = document.getElementById("ai-base-wrap");

  const headersWrap = document.getElementById("ai-headers-wrap");
  const syncProvider = () => {
    const entry = CATALOG.find((item) => item.id === providerSelect.value);
    const isCompatible = providerSelect.value === "custom" || providerSelect.value === "openai";
    baseWrap.classList.toggle("hidden", providerSelect.value !== "custom");
    headersWrap.classList.toggle("hidden", !isCompatible);
    renderPresets(providerSelect.value === "custom");
    const keyInput = document.getElementById("ai-key");
    keyInput.placeholder = entry?.hint || DN.t("settings.apikeyPlaceholder");
    const saved = SAVED.find((row) => row.provider === providerSelect.value && row.purpose === "planning");
    if (saved?.header_names?.length) {
      document.getElementById("ai-headers").value = saved.header_names.map((name) => name + ": ").join("\n");
    } else {
      document.getElementById("ai-headers").value = "";
    }
    if (saved) {
      document.getElementById("ai-model").value = saved.model || "";
      document.getElementById("ai-key-help").textContent =
        `${DN.t("settings.keyStored")}: ${saved.masked_key} — ${DN.t("settings.apikeyKeep")}`;
      if (saved.base_url) document.getElementById("ai-base").value = saved.base_url;
    } else {
      document.getElementById("ai-key-help").textContent = DN.t("settings.apikeyKeep");
    }
    if (entry?.docs) {
      document.getElementById("ai-key-help").innerHTML =
        `${document.getElementById("ai-key-help").textContent} · <a href="${entry.docs}" target="_blank" rel="noopener">${DN.t("settings.docs")}</a>`;
    }
    const list = document.getElementById("ai-model-list");
    list.innerHTML = (entry?.suggested_models || []).map((model) => `<option value="${model}"></option>`).join("");
  };
  providerSelect.addEventListener("change", syncProvider);
  syncProvider();

  function renderPresets(visible) {
    const host = document.getElementById("ai-presets");
    if (!host) return;
    host.innerHTML = visible
      ? PRESETS.map((preset) => `<button type="button" class="preset-chip" data-preset="${preset.id}">${DN.escapeHtml(preset.label)}</button>`).join("")
      : "";
    host.querySelectorAll("[data-preset]").forEach((button) => {
      button.addEventListener("click", () => {
        const preset = PRESETS.find((item) => item.id === button.dataset.preset);
        if (!preset) return;
        document.getElementById("ai-base").value = preset.base_url;
        document.getElementById("ai-model-list").innerHTML = (preset.models || [])
          .map((model) => `<option value="${model}"></option>`).join("");
        if (preset.models?.length) document.getElementById("ai-model").value = preset.models[0];
        DN.toast("ok", preset.label, preset.base_url);
      });
    });
  }

  document.getElementById("ai-load-models").addEventListener("click", async (event) => {
    const button = event.currentTarget;
    button.disabled = true;
    button.innerHTML = `<span class="spinner"></span>`;
    try {
      const purpose = document.getElementById("ai-purpose").value;
      const data = await DN.api(`/api/settings/ai/models?provider=${encodeURIComponent(providerSelect.value)}&purpose=${purpose}`);
      document.getElementById("ai-model-list").innerHTML =
        (data.models || []).map((model) => `<option value="${model}"></option>`).join("");
      if (data.models?.length) document.getElementById("ai-model").value = data.models[0];
      DN.toast(data.ok ? "ok" : "warn", data.ok ? DN.t("settings.modelsLoaded", { n: data.models.length }) : DN.t("settings.testFail"), data.message);
    } catch (error) {
      DN.toast("err", DN.t("common.error"), error.message);
    } finally {
      button.disabled = false;
      button.textContent = DN.t("settings.loadModels");
    }
  });

  const readHeaders = () => {
    const headers = {};
    const raw = document.getElementById("ai-headers").value || "";
    raw.split("\n").forEach((line) => {
      const trimmed = line.trim();
      if (!trimmed) return;
      const match = trimmed.match(/^([^:=]+)[:=]\s*(.*)$/);
      if (match) headers[match[1].trim()] = match[2].trim();
    });
    return headers;
  };

  document.getElementById("ai-save").addEventListener("click", async () => {
    const key = document.getElementById("ai-key").value.trim();
    if (!key) { DN.toast("warn", DN.t("settings.apikey")); return; }
    try {
      await DN.api("/api/settings/ai", {
        method: "POST",
        body: JSON.stringify({
          provider: providerSelect.value,
          purpose: document.getElementById("ai-purpose").value,
          api_key: key,
          model: document.getElementById("ai-model").value.trim(),
          base_url: document.getElementById("ai-base").value.trim(),
          extra_headers: readHeaders(),
        }),
      });
      document.getElementById("ai-key").value = "";
      DN.toast("ok", DN.t("settings.saved"));
      loadSettings();
    } catch (error) {
      DN.toast("err", DN.t("common.error"), error.message, 9000);
    }
  });

  document.getElementById("ai-test").addEventListener("click", async (event) => {
    const button = event.currentTarget;
    const result = document.getElementById("ai-result");
    button.disabled = true;
    button.innerHTML = `<span class="spinner"></span> ${DN.t("settings.testing")}`;
    result.innerHTML = "";
    try {
      const data = await DN.api("/api/settings/ai/test", {
        method: "POST",
        body: JSON.stringify({
          provider: providerSelect.value,
          purpose: document.getElementById("ai-purpose").value,
          api_key: document.getElementById("ai-key").value.trim() || null,
          model: document.getElementById("ai-model").value.trim(),
          base_url: document.getElementById("ai-base").value.trim(),
          extra_headers: readHeaders(),
        }),
      });
      result.innerHTML = `<div class="alert ${data.ok ? "info" : "err"}"><div>${DN.icon(data.ok ? "check" : "alert")}</div>
        <div><strong>${data.ok ? DN.t("settings.testOk") : DN.t("settings.testFail")}</strong><br>${DN.escapeHtml(data.message)}</div></div>`;
    } catch (error) {
      result.innerHTML = `<div class="alert err"><div>${DN.icon("alert")}</div><div><strong>${DN.t("settings.testFail")}</strong><br>${DN.escapeHtml(error.message)}</div></div>`;
    } finally {
      button.disabled = false;
      button.textContent = DN.t("settings.test");
    }
  });

  document.getElementById("ai-remove").addEventListener("click", () => {
    removeProvider(providerSelect.value, document.getElementById("ai-purpose").value);
  });
}

async function removeProvider(provider, purpose) {
  if (!confirm(DN.t("settings.removeConfirm"))) return;
  try {
    await DN.api(`/api/settings/ai/${encodeURIComponent(provider)}?purpose=${encodeURIComponent(purpose)}`, { method: "DELETE" });
    DN.toast("ok", DN.t("settings.removed"));
    loadSettings();
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message);
  }
}

document.addEventListener("DOMContentLoaded", loadSettings);
document.addEventListener("dn:lang", () => { if (CATALOG.length) loadSettings(); });
