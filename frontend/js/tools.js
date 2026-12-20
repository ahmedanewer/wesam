/* AI tools: one-click jobs that run real work on a project, no key needed. */

const TL_TOOLS = [
  {
    id: "clean",
    icon: "audio",
    title: "tools.clean",
    hint: "tools.cleanHint",
    async run(projectId) {
      const audio = await DN.api(`/api/projects/${projectId}/edit/audio`, {
        method: "PUT",
        body: JSON.stringify({ denoise: true, normalize: true }),
      });
      const result = await DN.api(`/api/projects/${projectId}/smart/apply`, {
        method: "POST",
        body: JSON.stringify({ kind: "silences" }),
      });
      return { message: DN.t("tools.cleanDone", { before: DN.fmtDuration(result.before), after: DN.fmtDuration(result.after) }) };
    },
  },
  {
    id: "vertical",
    icon: "editor",
    title: "tools.vertical",
    hint: "tools.verticalHint",
    async run(projectId) {
      const result = await DN.api(`/api/projects/${projectId}/edit/export`, {
        method: "PUT",
        body: JSON.stringify({ aspect: "9:16", resolution: "1080p", fit: "crop" }),
      });
      return { message: DN.t("tools.verticalDone", { size: `${result.edit.target_width}x${result.edit.target_height}` }) };
    },
  },
  {
    id: "highlights",
    icon: "spark",
    title: "tools.highlights",
    hint: "tools.highlightsHint",
    async run(projectId) {
      const result = await DN.api(`/api/projects/${projectId}/smart/apply`, {
        method: "POST",
        body: JSON.stringify({ kind: "highlights", target_duration: 30 }),
      });
      return { message: DN.t("tools.highlightsDone", { after: DN.fmtDuration(result.after) }) };
    },
  },
  {
    id: "black",
    icon: "film",
    title: "tools.black",
    hint: "tools.blackHint",
    async run(projectId) {
      const result = await DN.api(`/api/projects/${projectId}/smart/apply`, {
        method: "POST",
        body: JSON.stringify({ kind: "black" }),
      });
      return { message: DN.t("tools.blackDone", { after: DN.fmtDuration(result.after) }) };
    },
  },
  {
    id: "captions",
    icon: "captions",
    title: "tools.captions",
    hint: "tools.captionsHint",
    async run(projectId) {
      const started = await DN.api(`/api/projects/${projectId}/transcribe`, {
        method: "POST",
        body: JSON.stringify({ model: "base" }),
      });
      return { message: DN.t("tools.captionsStarted"), job: started.job };
    },
  },
];

const TOOLS = { projects: [], projectId: null, busy: null, results: {}, error: null, timers: {} };

async function loadTools() {
  const host = document.getElementById("tools-body");
  try {
    const data = await DN.api("/api/projects");
    TOOLS.projects = data.projects || [];
    if (!TOOLS.projectId || !TOOLS.projects.some((p) => p.id === TOOLS.projectId)) {
      TOOLS.projectId = TOOLS.projects.length ? TOOLS.projects[0].id : null;
    }
    renderTools();
  } catch (error) {
    host.innerHTML = `<div class="alert err"><div>${DN.icon("alert")}</div><div>${DN.escapeHtml(error.message)}</div></div>`;
  }
}

function renderTools() {
  const host = document.getElementById("tools-body");
  if (!host) return;
  host.innerHTML = `
    <div class="card">
      <div class="card-head"><h2>${DN.t("tools.title")}</h2><div class="spacer"></div>
        <span class="badge info">${DN.t("tools.phase")}</span></div>
      <p class="small muted">${DN.t("tools.hint")}</p>
      <div class="row" style="margin-top:12px">
        <label class="field grow"><span>${DN.t("tools.project")}</span>
          <select class="select" id="tools-project">
            ${TOOLS.projects.map((p) => `<option value="${p.id}" ${p.id === TOOLS.projectId ? "selected" : ""}>${DN.escapeHtml(p.name)}</option>`).join("")}
          </select></label>
        <button class="btn btn-sm btn-ghost" id="tools-refresh">${DN.t("common.refresh")}</button>
      </div>
    </div>
    ${TOOLS.error ? `<div class="alert err"><div>${DN.icon("alert")}</div><div dir="auto">${DN.escapeHtml(TOOLS.error)}</div></div>` : ""}
    <div class="tools-grid">
      ${TL_TOOLS.map((tool) => `
        <div class="card tool-card">
          <div class="tool-head">
            <div class="stat-icon">${DN.icon(tool.icon, 17)}</div>
            <div><strong>${DN.t(tool.title)}</strong><div class="small muted">${DN.t(tool.hint)}</div></div>
          </div>
          ${TOOLS.results[tool.id] ? `<div class="alert info" style="margin-top:10px"><div>${DN.icon("check")}</div>
            <div dir="auto">${DN.escapeHtml(TOOLS.results[tool.id].message || "")}</div></div>` : ""}
          <button class="btn btn-primary btn-sm" data-tool="${tool.id}"
            ${TOOLS.busy || !TOOLS.projectId ? "disabled" : ""}>
            ${TOOLS.busy === tool.id ? `<span class="spinner"></span>` : DN.icon(tool.icon, 15)} ${DN.t("tools.run")}</button>
        </div>`).join("")}
    </div>
    <p class="small muted">${DN.t("tools.note")}</p>`;

  const select = document.getElementById("tools-project");
  if (select) select.addEventListener("change", () => { TOOLS.projectId = select.value; renderTools(); });
  const refresh = document.getElementById("tools-refresh");
  if (refresh) refresh.addEventListener("click", loadTools);
  host.querySelectorAll("[data-tool]").forEach((button) => {
    button.addEventListener("click", () => runTool(button.dataset.tool));
  });
}

async function runTool(id) {
  const tool = TL_TOOLS.find((item) => item.id === id);
  if (!tool || !TOOLS.projectId || TOOLS.busy) return;
  TOOLS.busy = id;
  TOOLS.error = null;
  renderTools();
  try {
    const result = await tool.run(TOOLS.projectId);
    TOOLS.results[id] = result;
    DN.toast("ok", DN.t("tools.done"), result.message || "");
  } catch (error) {
    TOOLS.error = error.message;
    TOOLS.results[id] = null;
  } finally {
    TOOLS.busy = null;
    renderTools();
  }
}

document.addEventListener("DOMContentLoaded", loadTools);
document.addEventListener("dn:lang", loadTools);
