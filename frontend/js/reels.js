/* Auto Reels: a long video becomes a vertical short, cut from real analysis. */

const RL = { projects: [], sourceId: null, result: null, busy: false, error: null, job: null, timer: null };

async function loadReels() {
  const host = document.getElementById("reels-body");
  try {
    const data = await DN.api("/api/projects");
    RL.projects = (data.projects || []).filter((p) => (p.asset_count || 0) > 0);
    if (!RL.sourceId || !RL.projects.some((p) => p.id === RL.sourceId)) {
      RL.sourceId = RL.projects.length ? RL.projects[0].id : null;
    }
    renderReels();
  } catch (error) {
    host.innerHTML = `<div class="alert err"><div>${DN.icon("alert")}</div><div>${DN.escapeHtml(error.message)}</div></div>`;
  }
}

function renderReels() {
  const host = document.getElementById("reels-body");
  if (!host) return;
  const source = RL.projects.find((p) => p.id === RL.sourceId);
  host.innerHTML = `
    <div class="card">
      <div class="card-head"><h2>${DN.t("reels.title")}</h2><div class="spacer"></div>
        <span class="badge info">${DN.t("reels.phase")}</span></div>
      <p class="small muted">${DN.t("reels.hint")}</p>
      ${RL.projects.length ? `
        <div class="row" style="margin-top:14px">
          <label class="field grow"><span>${DN.t("reels.source")}</span>
            <select class="select" id="reel-source">
              ${RL.projects.map((p) => `<option value="${p.id}" ${p.id === RL.sourceId ? "selected" : ""}>${DN.escapeHtml(p.name)}</option>`).join("")}
            </select></label>
          <label class="field"><span>${DN.t("reels.length")}</span>
            <input class="input" type="number" id="reel-duration" min="5" max="180" value="30"></label>
          <label class="field"><span>${DN.t("reels.aspect")}</span>
            <select class="select" id="reel-aspect">
              <option value="9:16" selected>9:16</option><option value="1:1">1:1</option><option value="16:9">16:9</option>
            </select></label>
          <label class="field"><span>${DN.t("reels.resolution")}</span>
            <select class="select" id="reel-resolution">
              <option value="1080p" selected>1080p</option><option value="720p">720p</option>
            </select></label>
          <label class="check" style="margin-bottom:10px"><input type="checkbox" id="reel-captions" checked>
            <span>${DN.t("reels.captions")}</span></label>
          <button class="btn btn-primary" id="reel-create" ${RL.busy ? "disabled" : ""}>
            ${RL.busy ? `<span class="spinner"></span>` : DN.icon("reels", 16)} ${DN.t("reels.create")}</button>
        </div>
        <p class="small muted" style="margin-top:6px">${source && source.asset_count ? "" : DN.t("reels.noMedia")}</p>`
      : `<div class="empty">${DN.icon("folder")}<strong>${DN.t("reels.noProjects")}</strong>
          <button class="btn btn-primary btn-sm" onclick="location.href='projects.html#new'">${DN.t("projects.new")}</button></div>`}
    </div>

    ${RL.error ? `<div class="alert err"><div>${DN.icon("alert")}</div><div dir="auto">${DN.escapeHtml(RL.error)}</div></div>` : ""}

    ${RL.result ? `
      <div class="card">
        <div class="card-head"><h2>${DN.t("reels.result")}</h2><div class="spacer"></div>
          <span class="badge ok"><span class="dot"></span>${DN.fmtDuration(RL.result.reel.duration)}</span>
          <span class="badge">${RL.result.reel.segments} ${DN.t("editor.clips")}</span>
          <span class="badge">${RL.result.reel.aspect}</span></div>
        <ol class="plan-steps">${(RL.result.steps || []).map((step) => `<li dir="auto">${DN.escapeHtml(step)}</li>`).join("")}</ol>
        <div class="line small muted">${DN.t("reels.measured", { scenes: RL.result.analysis.scenes, silences: RL.result.analysis.silences })}</div>
        <div class="row" style="margin-top:12px">
          <button class="btn" onclick="location.href='editor.html?project=${RL.result.reel.project_id}'">${DN.t("reels.open")}</button>
          ${RL.result.reel.captions ? `<button class="btn btn-sm" id="reel-transcribe">${DN.t("reels.transcribe")}</button>` : ""}
          <button class="btn btn-sm btn-ghost" onclick="location.href='export.html'">${DN.t("reels.export")}</button>
        </div>
        ${RL.job ? `<div class="upload-progress" style="margin-top:12px">
            <div class="line"><span>${DN.escapeHtml(RL.job.message || DN.t("captions.working"))}</span>
              <span>${Math.round((RL.job.progress || 0) * 100)}%</span></div>
            <div class="meter"><span style="width:${Math.round((RL.job.progress || 0) * 100)}%"></span></div></div>` : ""}
      </div>` : ""}`;

  const sourceSelect = document.getElementById("reel-source");
  if (sourceSelect) sourceSelect.addEventListener("change", () => { RL.sourceId = sourceSelect.value; renderReels(); });
  const create = document.getElementById("reel-create");
  if (create) create.addEventListener("click", createReel);
  const transcribe = document.getElementById("reel-transcribe");
  if (transcribe) transcribe.addEventListener("click", transcribeReel);
}

async function createReel() {
  if (!RL.sourceId || RL.busy) return;
  RL.busy = true;
  RL.error = null;
  RL.result = null;
  renderReels();
  try {
    const duration = Number(document.getElementById("reel-duration").value) || 30;
    const aspect = document.getElementById("reel-aspect").value;
    const resolution = document.getElementById("reel-resolution").value;
    const captions = document.getElementById("reel-captions").checked;
    RL.result = await DN.api(`/api/projects/${RL.sourceId}/reels`, {
      method: "POST",
      body: JSON.stringify({ target_duration: duration, aspect, resolution, captions }),
    });
    DN.toast("ok", DN.t("reels.done"), `${DN.fmtDuration(RL.result.reel.duration)} · ${RL.result.reel.segments}`);
  } catch (error) {
    RL.error = error.message;
  } finally {
    RL.busy = false;
    renderReels();
  }
}

async function transcribeReel() {
  if (!RL.result) return;
  const projectId = RL.result.reel.project_id;
  try {
    const started = await DN.api(`/api/projects/${projectId}/transcribe`, {
      method: "POST",
      body: JSON.stringify({ language: null, model: "base" }),
    });
    RL.job = started.job;
    renderReels();
    pollReelJob(projectId, started.job.id);
  } catch (error) {
    RL.error = error.message;
    renderReels();
  }
}

function pollReelJob(projectId, jobId) {
  clearTimeout(RL.timer);
  RL.timer = setTimeout(async () => {
    try {
      const job = await DN.api(`/api/jobs/${jobId}`);
      RL.job = job;
      if (job.status === "queued" || job.status === "running") {
        renderReels();
        pollReelJob(projectId, jobId);
        return;
      }
      renderReels();
      if (job.status === "done") {
        DN.toast("ok", DN.t("captions.done"), job.output_name || "");
        await DN.api(`/api/projects/${projectId}/edit/export`, {
          method: "PUT",
          body: JSON.stringify({ burn_captions: true }),
        });
      } else {
        DN.toast("err", DN.t("captions.failed"), job.error || "", 9000);
      }
    } catch (error) {
      RL.error = error.message;
      renderReels();
    }
  }, 1200);
}

document.addEventListener("DOMContentLoaded", loadReels);
document.addEventListener("dn:lang", loadReels);
