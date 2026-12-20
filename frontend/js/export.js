/* Export centre: presets, a real queue, progress, and the history of exports. */

const EX = {
  projects: [],
  jobs: [],
  projectId: null,
  preset: "youtube",
  busy: false,
  timer: null,
};

const PRESETS = {
  youtube: { label: "export.preset.youtube", format: "mp4", resolution: "1080p", aspect: "16:9", fps: 30, quality: "high" },
  reels: { label: "export.preset.reels", format: "mp4", resolution: "1080p", aspect: "9:16", fps: 30, quality: "high" },
  square: { label: "export.preset.square", format: "mp4", resolution: "1080p", aspect: "1:1", fps: 30, quality: "high" },
  web: { label: "export.preset.web", format: "mp4", resolution: "720p", aspect: "source", fps: 25, quality: "standard" },
  archive: { label: "export.preset.archive", format: "mov", resolution: "source", aspect: "source", fps: 30, quality: "maximum" },
};

async function loadExportCentre() {
  const host = document.getElementById("export-body");
  try {
    const [projects, jobs] = await Promise.all([DN.api("/api/projects"), DN.api("/api/jobs")]);
    EX.projects = projects.projects || [];
    EX.jobs = (jobs.jobs || []).filter((job) => job.kind === "export");
    if (!EX.projectId || !EX.projects.some((p) => p.id === EX.projectId)) {
      EX.projectId = EX.projects.length ? EX.projects[0].id : null;
    }
    renderExportCentre();
    schedulePoll();
  } catch (error) {
    host.innerHTML = `<div class="alert err"><div>${DN.icon("alert")}</div><div>${DN.escapeHtml(error.message)}</div></div>`;
  }
}

function activeJobs() {
  return EX.jobs.filter((job) => job.status === "queued" || job.status === "running");
}

function renderExportCentre() {
  const host = document.getElementById("export-body");
  if (!host) return;
  const active = activeJobs();
  const finished = EX.jobs.filter((job) => job.status !== "queued" && job.status !== "running");
  const project = EX.projects.find((p) => p.id === EX.projectId);
  const preset = PRESETS[EX.preset];

  host.innerHTML = `
    <section class="export-presets">
      ${Object.entries(PRESETS).map(([key, value]) => `
        <button class="export-preset ${EX.preset === key ? "active" : ""}" data-preset="${key}">
          <strong>${DN.t(value.label)}</strong>
          <span>${value.format.toUpperCase()} · ${value.resolution === "source" ? DN.t("export.source") : value.resolution} · ${value.aspect === "source" ? DN.t("export.source") : value.aspect} · ${value.fps} fps</span>
        </button>`).join("")}
    </section>

    <div class="card">
      <div class="card-head"><h2>${DN.t("export.start")}</h2><div class="spacer"></div>
        <span class="badge info">${DN.t("export.phase")}</span></div>
      ${EX.projects.length ? `
        <div class="row">
          <label class="field grow"><span>${DN.t("export.project")}</span>
            <select class="select" id="export-project">
              ${EX.projects.map((p) => `<option value="${p.id}" ${p.id === EX.projectId ? "selected" : ""}>${DN.escapeHtml(p.name)}</option>`).join("")}
            </select></label>
          <div class="field"><span>${DN.t("export.settings")}</span>
            <strong class="mono" dir="ltr">${preset.format.toUpperCase()} · ${preset.resolution} · ${preset.aspect} · ${preset.fps}fps · ${preset.quality}</strong></div>
          <button class="btn btn-primary" id="export-start" ${EX.busy || active.length >= 1 ? "" : ""}>
            ${DN.icon("export", 16)} ${DN.t("export.go")}</button>
        </div>
        <p class="small muted" style="margin-top:8px">
          ${project && project.asset_count === 0 ? DN.t("export.noMedia") : DN.t("export.hint")}
        </p>` : `<div class="empty">${DN.icon("folder")}<strong>${DN.t("export.noProjects")}</strong>
          <button class="btn btn-primary btn-sm" onclick="location.href='projects.html#new'">${DN.t("projects.new")}</button></div>`}
    </div>

    <div class="card">
      <div class="card-head"><h2>${DN.t("export.queue")}</h2><div class="spacer"></div>
        <span class="badge">${DN.t("export.running", { n: active.length })}</span></div>
      <div id="export-queue">${active.length ? active.map(queueRow).join("") : `<div class="empty small">${DN.t("export.queueEmpty")}</div>`}</div>
    </div>

    <div class="card">
      <div class="card-head"><h2>${DN.t("export.history")}</h2><div class="spacer"></div>
        <button class="btn btn-sm btn-ghost" id="export-refresh">${DN.t("common.refresh")}</button></div>
      <div id="export-history">${finished.length ? finished.map(historyRow).join("") : `<div class="empty small">${DN.t("export.historyEmpty")}</div>`}</div>
    </div>`;

  host.querySelectorAll("[data-preset]").forEach((button) => {
    button.addEventListener("click", () => { EX.preset = button.dataset.preset; renderExportCentre(); });
  });
  const select = document.getElementById("export-project");
  if (select) select.addEventListener("change", () => { EX.projectId = select.value; renderExportCentre(); });
  const start = document.getElementById("export-start");
  if (start) start.addEventListener("click", startExport);
  const refresh = document.getElementById("export-refresh");
  if (refresh) refresh.addEventListener("click", loadExportCentre);
  wireJobButtons();
}

function queueRow(job) {
  const percent = Math.round((job.progress || 0) * 100);
  return `<div class="queue-row">
    <div class="queue-main">
      <strong dir="auto">${DN.escapeHtml(job.project_name || job.project_id)}</strong>
      <span class="small muted">${DN.escapeHtml(job.output_name || "")} · ${DN.escapeHtml(job.message || job.status)}</span>
      <div class="meter" style="margin-top:8px"><span style="width:${percent}%"></span></div>
    </div>
    <span class="badge">${percent}%</span>
    <button class="btn btn-sm btn-danger" data-cancel="${job.id}">${DN.t("export.stop")}</button>
  </div>`;
}

function historyRow(job) {
  const done = job.status === "done";
  const badge = done ? `<span class="badge ok"><span class="dot"></span>${DN.t("export.done")}</span>`
    : job.status === "failed" ? `<span class="badge err">${DN.t("export.failed")}</span>`
    : `<span class="badge warn">${DN.t("export.cancelled")}</span>`;
  const size = job.file_size ? DN.fmtBytes(job.file_size) : "";
  return `<div class="history-row">
    <div class="history-main">
      <strong dir="auto">${DN.escapeHtml(job.project_name || job.project_id)}</strong>
      <span class="small muted" dir="auto">${DN.escapeHtml(job.output_name || "")} ${size ? "· " + size : ""} · ${DN.fmtDate(job.created_at)}</span>
      ${job.error ? `<span class="small" style="color:#fca5a5" dir="auto">${DN.escapeHtml(job.error)}</span>` : ""}
    </div>
    ${badge}
    ${done ? `<a class="btn btn-sm" href="${job.file_url}" download>${DN.t("export.download")}</a>` : ""}
  </div>`;
}

function wireJobButtons() {
  document.querySelectorAll("[data-cancel]").forEach((button) => {
    button.addEventListener("click", async () => {
      try {
        await DN.api(`/api/jobs/${button.dataset.cancel}/cancel`, { method: "POST" });
        await loadExportCentre();
      } catch (error) {
        DN.toast("err", DN.t("common.error"), error.message);
      }
    });
  });
}

async function startExport() {
  if (!EX.projectId) return;
  const preset = PRESETS[EX.preset];
  EX.busy = true;
  renderExportCentre();
  try {
    await DN.api(`/api/projects/${EX.projectId}/edit/export`, {
      method: "PUT",
      body: JSON.stringify({
        format: preset.format,
        resolution: preset.resolution,
        aspect: preset.aspect,
        fps: preset.fps,
        quality: preset.quality,
      }),
    });
    const started = await DN.api(`/api/projects/${EX.projectId}/export`, { method: "POST" });
    DN.toast("ok", DN.t("export.started"), started.job?.output_name || "");
    await loadExportCentre();
  } catch (error) {
    DN.toast("err", DN.t("export.failedStart"), error.message, 9000);
  } finally {
    EX.busy = false;
    renderExportCentre();
  }
}

function schedulePoll() {
  clearTimeout(EX.timer);
  if (!activeJobs().length) return;
  EX.timer = setTimeout(async () => {
    try {
      const data = await DN.api("/api/jobs");
      EX.jobs = (data.jobs || []).filter((job) => job.kind === "export");
      renderExportCentre();
    } catch (error) {
      /* the next tick tries again */
    }
    schedulePoll();
  }, 1200);
}

document.addEventListener("DOMContentLoaded", loadExportCentre);
document.addEventListener("dn:lang", loadExportCentre);
