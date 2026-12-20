/* Editor: media bin, preview, project details, edit list (trim/split/speed/volume),
   export with real progress and cancellation. Phase 2. */

const ED = {
  project: null,
  edit: null,
  jobs: [],
  selectedAssetId: null,
  selectedSegmentId: null,
  activeJobId: null,
  pollTimer: null,
  canUndo: false,
  canRedo: false,
  history: [],
  plan: null,
  messages: [],
  assistantBusy: false,
  aiReady: false,
  aiProvider: "",
  smart: { facts: null, proposal: null, busy: false, analysing: false, error: null, highlightSeconds: 30 },
  captions: { track: null, job: null, busy: false, error: null, model: "base", language: "", timer: null },
  audio: { busy: false, error: null },
};

function projectId() {
  return new URLSearchParams(location.search).get("project");
}

async function loadEditor() {
  const id = projectId();
  const host = document.getElementById("editor-body");
  if (!id) {
    host.innerHTML = `<div class="card"><div class="empty">${DN.icon("editor", 30)}
      <strong>${DN.t("editor.noProject")}</strong><div>${DN.t("editor.pickProject")}</div>
      <button class="btn btn-primary btn-sm" onclick="location.href='projects.html#new'">${DN.t("projects.new")}</button></div></div>`;
    return;
  }
  try {
    if (!window.DN_HEALTH) {
      try { window.DN_HEALTH = await DN.api("/api/health"); } catch { /* the top bar reports it */ }
    }
    ED.project = await DN.api(`/api/projects/${id}`);
    await refreshEdit();
    await loadAiStatus();
  } catch (error) {
    host.innerHTML = `<div class="card"><div class="alert err"><div>${DN.icon("alert")}</div><div>${DN.escapeHtml(error.message)}</div></div></div>`;
    return;
  }
  document.getElementById("page-title").textContent = ED.project.name;
  document.getElementById("page-sub").textContent = DN.t("editor.sub");
  renderEditor();
  const firstVideo = ED.project.assets.find((asset) => asset.kind === "video") || ED.project.assets[0];
  if (firstVideo) selectAsset(firstVideo.id);
  resumeActiveJob();
}

async function loadAiStatus() {
  try {
    const data = await DN.api("/api/settings/ai");
    const planning = (data.providers || []).find((row) => row.purpose === "planning");
    ED.aiReady = Boolean(planning);
    ED.aiProvider = planning ? `${planning.label}${planning.model ? " · " + planning.model : ""}` : "";
  } catch (error) {
    ED.aiReady = false;
    ED.aiProvider = "";
  }
}

async function refreshEdit() {
  const data = await DN.api(`/api/projects/${ED.project.id}/edit`);
  ED.edit = data.edit;
  ED.jobs = data.jobs || [];
  ED.canUndo = Boolean(data.can_undo);
  ED.canRedo = Boolean(data.can_redo);
  ED.history = data.history || [];
}

function renderEditor() {
  const host = document.getElementById("editor-body");
  host.innerHTML = `
    <div class="editor-layout">
      <div class="card bin">
        <div class="card-head"><h2>${DN.t("editor.bin")}</h2><div class="spacer"></div>
          <span class="badge">${DN.t("projects.assets", { n: ED.project.assets.length })}</span></div>
        <div class="dropzone" id="dropzone">
          ${DN.icon("upload", 26)}
          <strong>${DN.t("editor.upload")}</strong>
          <span>${DN.t("editor.uploadHint", { n: window.DN_HEALTH?.max_upload_mb ?? "—" })}</span>
        </div>
        <input type="file" id="file-input" class="hidden" multiple
               accept=".mp4,.mov,.avi,.webm,.mkv,.m4v,.mp3,.wav,.m4a,.aac,.ogg,.flac,.png,.jpg,.jpeg,.webp">
        <div id="upload-status" class="upload-progress hidden"></div>
        <div id="asset-list" class="list"></div>
      </div>

      <div class="card preview-panel">
        <div class="card-head"><h2>${DN.t("editor.preview")}</h2><div class="spacer"></div>
          <span class="badge" id="preview-badge"></span></div>
        <div class="stage" id="stage">
          <div class="placeholder">${DN.icon("film", 28)}<span>${DN.t("editor.selectAsset")}</span></div>
        </div>
        <div class="transport hidden" id="transport">
          <button class="btn btn-sm btn-icon" id="play-toggle">${DN.icon("play", 15)}</button>
          <input type="range" id="seek" min="0" max="100" value="0" step="0.1">
          <span class="time-readout" id="time-readout" dir="ltr">0:00 / 0:00</span>
        </div>
        <div id="asset-details"></div>
      </div>

      <div class="card inspector">
        <div class="card-head"><h2>${DN.t("editor.project")}</h2></div>
        <div class="field"><label>${DN.t("meta.name")}</label>
          <input class="input" id="pj-name" dir="auto" maxlength="120" value="${DN.escapeHtml(ED.project.name)}"></div>
        <div class="field"><label>${DN.t("meta.type")}</label>
          <select class="select" id="pj-type">
            ${["general", "advertisement", "social", "educational", "documentary"].map((type) =>
              `<option value="${type}" ${ED.project.project_type === type ? "selected" : ""}>${DN.t("type." + type)}</option>`).join("")}
          </select></div>
        <div class="row">
          <div class="field grow"><label>${DN.t("meta.aspect")}</label>
            <select class="select" id="pj-aspect">
              ${["16:9", "9:16", "1:1", "4:5"].map((aspect) =>
                `<option value="${aspect}" ${ED.project.aspect === aspect ? "selected" : ""}>${aspect}</option>`).join("")}
            </select></div>
          <div class="field grow"><label>${DN.t("meta.language")}</label>
            <select class="select" id="pj-language">
              <option value="ar" ${ED.project.language === "ar" ? "selected" : ""}>العربية</option>
              <option value="en" ${ED.project.language === "en" ? "selected" : ""}>English</option>
            </select></div>
        </div>
        <button class="btn btn-primary btn-sm" id="save-project">${DN.t("common.save")}</button>
        <hr style="border:none;border-top:1px solid var(--border-soft);margin:16px 0">
        <div id="export-panel"></div>
      </div>
    </div>

    <div class="card" id="smart-card"></div>
    <div class="card" id="audio-card"></div>
    <div class="card" id="captions-card"></div>
    <div class="card" id="assistant-card"></div>
    <div class="card" id="editlist-card"></div>
    <div class="timeline-shell" id="timeline-card"></div>`;

  if (window.DESIGN) DESIGN.mountEditor(host, ED.project, ED.edit);
  renderAssets();
  renderSmart();
  renderAudio();
  renderCaptions();
  loadCaptions();
  renderAssistant();
  renderEditList();
  renderTimeline();
  renderExportPanel();
  wireUpload();
  document.getElementById("save-project").addEventListener("click", saveProject);
}

/* ---------- media bin ---------- */

function renderAssets() {
  const list = document.getElementById("asset-list");
  if (!list) return;
  if (!ED.project.assets.length) {
    list.innerHTML = `<div class="empty">${DN.icon("film")}<span>${DN.t("editor.noAssets")}</span></div>`;
    return;
  }
  list.innerHTML = ED.project.assets.map((asset) => {
    const thumb = asset.thumbnail_url ? `<img src="${asset.thumbnail_url}" alt="">` : DN.icon(asset.kind === "audio" ? "audio" : "film", 16);
    const bits = [asset.kind];
    if (asset.duration) bits.push(DN.fmtDuration(asset.duration));
    if (asset.width) bits.push(`${asset.width}×${asset.height}`);
    bits.push(DN.fmtBytes(asset.size_bytes));
    const canAdd = asset.kind === "video";
    return `<div class="asset ${ED.selectedAssetId === asset.id ? "active" : ""}" data-id="${asset.id}">
      <div class="asset-thumb">${thumb}</div>
      <div class="asset-info">
        <strong class="truncate" dir="auto" title="${DN.escapeHtml(asset.original_name)}">${DN.escapeHtml(asset.original_name)}</strong>
        <span>${bits.join(" · ")}</span>
      </div>
      ${canAdd ? `<button class="btn btn-sm btn-ghost" data-add="${asset.id}" title="${DN.t("editor.addClip")}">${DN.icon("plus", 14)}</button>` : ""}
    </div>`;
  }).join("");
  list.querySelectorAll(".asset").forEach((el) => {
    el.addEventListener("click", (event) => {
      if (event.target.closest("[data-add]")) return;
      selectAsset(el.dataset.id);
    });
  });
  list.querySelectorAll("[data-add]").forEach((button) => {
    button.addEventListener("click", () => addClip(button.dataset.add));
  });
}

function selectAsset(id) {
  ED.selectedAssetId = id;
  renderAssets();
  const asset = ED.project.assets.find((a) => a.id === id);
  if (!asset) return;
  const stage = document.getElementById("stage");
  const transport = document.getElementById("transport");
  const url = asset.file_url;
  if (asset.kind === "image") {
    stage.innerHTML = `<img src="${url}" alt="${DN.escapeHtml(asset.original_name)}">`;
    transport.classList.add("hidden");
  } else if (asset.kind === "audio") {
    stage.innerHTML = `<audio id="player" src="${url}" controls style="width:80%"></audio>`;
    transport.classList.add("hidden");
  } else {
    const poster = asset.thumbnail_url ? ` poster="${asset.thumbnail_url}"` : "";
    stage.innerHTML = `<video id="player" src="${url}"${poster} preload="metadata" playsinline></video>`;
    transport.classList.remove("hidden");
    const player = document.getElementById("player");
    player.addEventListener("error", () => {
      stage.innerHTML = `<div class="placeholder">${DN.icon("alert", 26)}
        <span>${DN.t("editor.playbackError")}</span>
        <span class="small mono" dir="auto">${DN.escapeHtml(asset.original_name)}</span></div>`;
    });
    wireTransport();
  }
  renderDetails(asset);
  const badge = document.getElementById("preview-badge");
  if (badge) badge.textContent = asset.kind;
}

function wireTransport() {
  const player = document.getElementById("player");
  const seek = document.getElementById("seek");
  const toggle = document.getElementById("play-toggle");
  const readout = document.getElementById("time-readout");
  if (!player) return;
  const update = () => {
    const duration = player.duration || 0;
    seek.max = duration || 100;
    seek.value = player.currentTime || 0;
    readout.textContent = `${DN.fmtDuration(player.currentTime)} / ${DN.fmtDuration(duration)}`;
    toggle.innerHTML = player.paused ? DN.icon("play", 15) : DN.icon("pause", 15);
  };
  player.addEventListener("loadedmetadata", update);
  player.addEventListener("timeupdate", update);
  player.addEventListener("play", update);
  player.addEventListener("pause", update);
  toggle.onclick = () => { if (player.paused) player.play(); else player.pause(); };
  seek.oninput = () => { player.currentTime = Number(seek.value); };
  update();
}

function renderDetails(asset) {
  const host = document.getElementById("asset-details");
  if (!host) return;
  const rows = [
    [DN.t("meta.name"), asset.original_name],
    [DN.t("meta.duration"), asset.duration ? DN.fmtDuration(asset.duration) : "—"],
    [DN.t("meta.resolution"), asset.width ? `${asset.width}×${asset.height}` : "—"],
    [DN.t("meta.fps"), asset.fps ? Number(asset.fps).toFixed(2) : "—"],
    [DN.t("meta.size"), DN.fmtBytes(asset.size_bytes)],
    [DN.t("meta.codec"), [asset.video_codec, asset.audio_codec].filter(Boolean).join(" / ") || "—"],
    [DN.t("meta.audio"), asset.has_audio ? DN.t("common.yes") : DN.t("common.no")],
    [DN.t("meta.created"), DN.fmtDate(asset.created_at)],
  ];
  host.innerHTML = `<div class="card-head" style="margin-top:14px"><h2>${DN.t("editor.details")}</h2>
      <div class="spacer"></div>
      <button class="btn btn-sm btn-danger" id="delete-asset">${DN.icon("trash", 14)} ${DN.t("editor.deleteAsset")}</button>
    </div>
    <div class="meta-grid">${rows.map(([label, value]) =>
      `<div class="meta-cell"><span>${label}</span><strong class="truncate" dir="auto" title="${DN.escapeHtml(value)}">${DN.escapeHtml(value)}</strong></div>`).join("")}
    </div>`;
  document.getElementById("delete-asset").addEventListener("click", () => deleteAsset(asset.id));
}

/* ---------- edit list ---------- */

async function addClip(assetId) {
  try {
    const asset = ED.project.assets.find((a) => a.id === assetId);
    const data = await DN.api(`/api/projects/${ED.project.id}/edit/segments`, {
      method: "POST",
      body: JSON.stringify({ asset_id: assetId, start: 0, end: asset?.duration ?? null }),
    });
    ED.edit = data.edit;
    ED.selectedSegmentId = data.edit.segments[data.edit.segments.length - 1]?.id || null;
    renderEditList(); renderTimeline(); renderExportPanel();
    DN.toast("ok", DN.t("editor.clipAdded"), asset?.original_name || "");
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message, 9000);
  }
}

function renderEditList() {
  const host = document.getElementById("editlist-card");
  if (!host) return;
  const segments = ED.edit?.segments || [];
  host.innerHTML = `
    <div class="card-head">
      <h2>${DN.t("editor.editList")}</h2>
      <div class="spacer"></div>
      <span class="badge">${segments.length} · ${DN.fmtDuration(ED.edit?.total_duration || 0)}</span>
      <button class="btn btn-sm btn-ghost" id="undo-edit" ${ED.canUndo ? "" : "disabled"} title="${DN.t("editor.undo")}">⟲ ${DN.t("editor.undo")}</button>
      <button class="btn btn-sm btn-ghost" id="redo-edit" ${ED.canRedo ? "" : "disabled"} title="${DN.t("editor.redo")}">⟳ ${DN.t("editor.redo")}</button>
      <button class="btn btn-sm btn-ghost" id="add-selected">${DN.icon("plus", 14)} ${DN.t("editor.addSelected")}</button>
    </div>
    ${segments.length ? `<div class="editlist">${segments.map((segment, index) => segmentRow(segment, index, segments.length)).join("")}</div>`
      : `<div class="empty">${DN.icon("editor")}<strong>${DN.t("editor.editEmpty")}</strong><span>${DN.t("editor.editEmptyHint")}</span></div>`}`;

  host.querySelector("#undo-edit").addEventListener("click", undoEdit);
  host.querySelector("#redo-edit").addEventListener("click", redoEdit);
  host.querySelector("#add-selected").addEventListener("click", () => {
    if (ED.selectedAssetId) addClip(ED.selectedAssetId);
    else DN.toast("warn", DN.t("editor.selectAsset"));
  });
  host.querySelectorAll("[data-seg]").forEach((row) => {
    row.addEventListener("click", (event) => {
      if (event.target.closest("button, input")) return;
      ED.selectedSegmentId = row.dataset.seg;
      const segment = segments.find((s) => s.id === row.dataset.seg);
      if (segment) previewSegment(segment);
      renderEditList(); renderTimeline();
    });
  });
  host.querySelectorAll("[data-patch]").forEach((input) => {
    input.addEventListener("change", () => {
      const value = Number(input.value);
      if (!Number.isFinite(value)) { renderEditList(); return; }
      patchSegment(input.dataset.seg, { [input.dataset.patch]: value });
    });
  });
  host.querySelectorAll("[data-split]").forEach((button) => {
    button.addEventListener("click", () => splitSegment(button.dataset.split));
  });
  host.querySelectorAll("[data-del]").forEach((button) => {
    button.addEventListener("click", () => deleteSegment(button.dataset.del));
  });
  host.querySelectorAll("[data-move]").forEach((button) => {
    button.addEventListener("click", () => moveSegment(button.dataset.move, Number(button.dataset.dir)));
  });
}

function segmentRow(segment, index, total) {
  const active = ED.selectedSegmentId === segment.id ? "active" : "";
  return `<div class="seg ${active}" data-seg="${segment.id}">
    <div class="seg-index">${index + 1}</div>
    <div class="seg-main">
      <strong class="truncate" dir="auto">${DN.escapeHtml(segment.asset_name)}</strong>
      <span class="small muted">${DN.t("editor.out")}: ${DN.fmtDuration(segment.output_duration)}${segment.missing ? " · " + DN.t("editor.missingFile") : ""}</span>
    </div>
    <label class="seg-field"><span>${DN.t("editor.in")}</span>
      <input type="number" step="0.1" min="0" value="${segment.start.toFixed(2)}" data-patch="start" data-seg="${segment.id}"></label>
    <label class="seg-field"><span>${DN.t("editor.out")}</span>
      <input type="number" step="0.1" min="0" value="${(segment.end ?? 0).toFixed(2)}" data-patch="end" data-seg="${segment.id}"></label>
    <label class="seg-field"><span>${DN.t("editor.speed")}</span>
      <input type="number" step="0.25" min="0.25" max="4" value="${segment.speed}" data-patch="speed" data-seg="${segment.id}"></label>
    <label class="seg-field"><span>${DN.t("editor.volume")}</span>
      <input type="number" step="0.1" min="0" max="2" value="${segment.volume}" data-patch="volume" data-seg="${segment.id}"></label>
    <div class="seg-actions">
      <button class="btn btn-sm btn-ghost" data-split="${segment.id}" title="${DN.t("editor.splitAt")}">${DN.icon("editor", 14)}</button>
      <button class="btn btn-sm btn-ghost" data-move="${segment.id}" data-dir="-1" ${index === 0 ? "disabled" : ""} title="${DN.t("editor.moveUp")}">↑</button>
      <button class="btn btn-sm btn-ghost" data-move="${segment.id}" data-dir="1" ${index === total - 1 ? "disabled" : ""} title="${DN.t("editor.moveDown")}">↓</button>
      <button class="btn btn-sm btn-danger" data-del="${segment.id}" title="${DN.t("common.delete")}">${DN.icon("trash", 14)}</button>
    </div>
  </div>`;
}

async function patchSegment(segmentId, patch) {
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/edit/segments/${segmentId}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    });
    ED.edit = data.edit;
    renderEditList(); renderTimeline(); renderExportPanel();
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message, 9000);
    renderEditList();
  }
}

async function deleteSegment(segmentId) {
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/edit/segments/${segmentId}`, { method: "DELETE" });
    ED.edit = data.edit;
    if (ED.selectedSegmentId === segmentId) ED.selectedSegmentId = null;
    renderEditList(); renderTimeline(); renderExportPanel();
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message);
  }
}

async function splitSegment(segmentId) {
  const segment = ED.edit.segments.find((s) => s.id === segmentId);
  const player = document.getElementById("player");
  if (!segment) return;
  let at = segment.start + ((segment.end ?? segment.start) - segment.start) / 2;
  if (player && ED.selectedAssetId === segment.asset_id) {
    const current = player.currentTime;
    if (current > segment.start + 0.1 && current < (segment.end ?? 0) - 0.1) at = current;
  }
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/edit/segments/${segmentId}/split`, {
      method: "POST",
      body: JSON.stringify({ at: Number(at.toFixed(3)) }),
    });
    ED.edit = data.edit;
    renderEditList(); renderTimeline(); renderExportPanel();
    DN.toast("ok", DN.t("editor.splitDone"), DN.fmtDuration(at));
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message);
  }
}

async function moveSegment(segmentId, direction) {
  const ids = ED.edit.segments.map((s) => s.id);
  const index = ids.indexOf(segmentId);
  const target = index + direction;
  if (index < 0 || target < 0 || target >= ids.length) return;
  [ids[index], ids[target]] = [ids[target], ids[index]];
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/edit/reorder`, {
      method: "POST",
      body: JSON.stringify({ order: ids }),
    });
    ED.edit = data.edit;
    renderEditList(); renderTimeline(); renderExportPanel();
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message);
  }
}

function previewSegment(segment) {
  const asset = ED.project.assets.find((a) => a.id === segment.asset_id);
  if (!asset) return;
  if (ED.selectedAssetId !== asset.id) selectAsset(asset.id);
  const player = document.getElementById("player");
  if (!player) return;
  const seekToStart = () => {
    player.currentTime = segment.start;
    const stopAtEnd = () => {
      if (player.currentTime >= (segment.end || asset.duration) - 0.02) {
        player.pause();
        player.removeEventListener("timeupdate", stopAtEnd);
      }
    };
    player.addEventListener("timeupdate", stopAtEnd);
  };
  if (player.readyState >= 1) seekToStart();
  else player.addEventListener("loadedmetadata", seekToStart, { once: true });
}

/* ---------- AI assistant (phase 3) ---------- */

function renderAssistant() {
  const host = document.getElementById("assistant-card");
  if (!host) return;
  const plan = ED.plan;
  const messages = ED.messages.map((message) => {
    if (message.role === "user") {
      return `<div class="msg user"><div class="bubble" dir="auto">${DN.escapeHtml(message.text)}</div></div>`;
    }
    const p = message.plan;
    return `<div class="msg ai"><div class="bubble">
      <div class="plan-summary" dir="auto">${DN.escapeHtml(p.summary || "")}</div>
      ${(p.steps || []).length ? `<ol class="plan-steps">${p.steps.map((step) => `<li dir="auto">${DN.escapeHtml(step)}</li>`).join("")}</ol>` : ""}
      ${p.result ? `<div class="plan-result">${DN.t("editor.planResult")}: ${p.result.segments} ${DN.t("editor.clips")} · ${DN.fmtDuration(p.result.duration)} · ${p.result.export.aspect} ${p.result.export.resolution}</div>` : ""}
      <div class="plan-meta">${DN.escapeHtml(p.provider || "")}${p.model ? " · " + DN.escapeHtml(p.model) : ""}</div>
    </div></div>`;
  }).join("");

  host.innerHTML = `
    <div class="card-head">
      <h2>${DN.t("assistant.title")}</h2>
      <div class="spacer"></div>
      <span class="badge info">${DN.t("assistant.phase")}</span>
    </div>
    <p class="small muted">${DN.t("assistant.hint")}</p>
    ${ED.aiReady ? `<div class="line small" style="margin-top:6px"><span class="badge ok"><span class="dot"></span>${DN.t("assistant.provider")}: ${DN.escapeHtml(ED.aiProvider)}</span></div>`
      : `<div class="alert warn" style="margin:10px 0"><div>${DN.icon("alert")}</div>
          <div>${DN.t("assistant.noKey")} <a href="settings.html">${DN.t("assistant.openSettings")}</a></div></div>`}
    <div class="chat" id="chat-log">${messages || `<div class="empty small">${DN.t("assistant.empty")}</div>`}</div>
    <div class="assistant-input">
      <textarea class="textarea" id="assistant-text" rows="2" dir="auto" placeholder="${DN.t("assistant.placeholder")}" ${ED.aiReady ? "" : "disabled"}></textarea>
      <div class="assistant-actions">
        <button class="btn btn-primary" id="assistant-plan" ${ED.assistantBusy || !ED.aiReady ? "disabled" : ""}>
          ${ED.assistantBusy ? `<span class="spinner"></span>` : DN.icon("spark", 15)} ${DN.t("assistant.plan")}</button>
        ${plan ? `<button class="btn btn-ghost" id="assistant-discard">${DN.t("assistant.discard")}</button>` : ""}
        ${plan ? `<button class="btn" id="assistant-apply">${DN.icon("check", 15)} ${DN.t("assistant.apply")}</button>` : ""}
      </div>
    </div>
    <div id="assistant-error"></div>`;

  const textarea = document.getElementById("assistant-text");
  document.getElementById("assistant-plan").addEventListener("click", () => requestPlan(textarea.value));
  textarea.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) requestPlan(textarea.value);
  });
  const apply = document.getElementById("assistant-apply");
  if (apply) apply.addEventListener("click", applyPlan);
  const discard = document.getElementById("assistant-discard");
  if (discard) discard.addEventListener("click", discardPlan);
}

async function requestPlan(instruction) {
  const text = (instruction || "").trim();
  if (text.length < 2) { DN.toast("warn", DN.t("assistant.needText")); return; }
  ED.assistantBusy = true;
  renderAssistant();
  const errorHost = document.getElementById("assistant-error");
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/assistant/plan`, {
      method: "POST",
      body: JSON.stringify({ instruction: text }),
    });
    ED.plan = data.plan;
    ED.messages.push({ role: "user", text });
    ED.messages.push({ role: "assistant", plan: data.plan });
  } catch (error) {
    if (errorHost) errorHost.innerHTML = `<div class="alert err" style="margin-top:10px"><div>${DN.icon("alert")}</div>
      <div><strong>${DN.t("assistant.failed")}</strong><br><span dir="auto">${DN.escapeHtml(error.message)}</span></div></div>`;
  } finally {
    ED.assistantBusy = false;
    renderAssistant();
    if (ED.plan) {
      const box = document.getElementById("assistant-text");
      if (box) box.value = "";
      const log = document.getElementById("chat-log");
      if (log) log.scrollTop = log.scrollHeight;
    }
  }
}

async function applyPlan() {
  if (!ED.plan) return;
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/assistant/apply`, {
      method: "POST",
      body: JSON.stringify({ plan_id: ED.plan.id }),
    });
    ED.edit = data.edit;
    ED.plan = null;
    ED.messages = [];
    await refreshEdit();
    renderAssistant(); renderEditList(); renderTimeline(); renderExportPanel();
    DN.toast("ok", DN.t("assistant.applied"), (data.steps || []).join(" · "));
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message, 9000);
  }
}

async function discardPlan() {
  if (!ED.plan) return;
  try {
    await DN.api(`/api/projects/${ED.project.id}/assistant/discard`, {
      method: "POST",
      body: JSON.stringify({ plan_id: ED.plan.id }),
    });
  } catch (error) {
    /* discarding is best effort; the plan simply stays proposed */
  }
  ED.plan = null;
  ED.messages = [];
  renderAssistant();
}

async function undoEdit() {
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/undo`, { method: "POST" });
    ED.edit = data.edit;
    ED.canUndo = Boolean(data.can_undo);
    ED.canRedo = Boolean(data.can_redo);
    ED.history = data.history || [];
    renderEditList(); renderTimeline(); renderExportPanel();
    DN.toast("ok", DN.t("editor.undone"));
  } catch (error) {
    DN.toast("warn", DN.t("common.error"), error.message);
  }
}

async function redoEdit() {
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/redo`, { method: "POST" });
    ED.edit = data.edit;
    ED.canUndo = Boolean(data.can_undo);
    ED.canRedo = Boolean(data.can_redo);
    ED.history = data.history || [];
    renderEditList(); renderTimeline(); renderExportPanel();
    DN.toast("ok", DN.t("editor.redone"));
  } catch (error) {
    DN.toast("warn", DN.t("common.error"), error.message);
  }
}

/* ---------- timeline (real clips, read-only until phase 6) ---------- */

function renderTimeline() {
  const host = document.getElementById("timeline-card");
  if (!host) return;
  const segments = ED.edit?.segments || [];
  const total = Math.max(0.001, ED.edit?.total_duration || 0);
  host.innerHTML = `
    <div class="card-head">
      <h2>${DN.t("editor.timeline")}</h2>
      <div class="spacer"></div>
      <span class="badge">${DN.t("meta.duration")}: ${DN.fmtDuration(total)}</span>
      <span class="badge warn">${DN.t("phase")} 6</span>
    </div>
    <div class="track">
      <div class="track-label">${DN.t("editor.track.video")}</div>
      <div class="track-lane" style="position:relative; overflow:hidden;">
        ${segments.length ? segments.map((segment) => {
          const width = Math.max(2, (segment.output_duration / total) * 100);
          const left = (segment.offset / total) * 100;
          return `<div class="timeline-clip ${ED.selectedSegmentId === segment.id ? "active" : ""}"
            data-clip="${segment.id}" title="${DN.escapeHtml(segment.asset_name)} — ${DN.fmtDuration(segment.output_duration)}"
            style="inset-inline-start:${left}%; width:${width}%">
            <span class="truncate">${DN.escapeHtml(segment.asset_name)}</span></div>`;
        }).join("") : `<span>${DN.t("editor.emptyTrack")}</span>`}
      </div>
    </div>
    <div class="track">
      <div class="track-label">${DN.t("editor.track.text")}</div>
      <div class="track-lane"><span>${DN.t("editor.emptyTrack")} · ${DN.t("phase")} 5</span></div>
    </div>
    <div class="track">
      <div class="track-label">${DN.t("editor.track.audio")}</div>
      <div class="track-lane"><span>${DN.t("editor.emptyTrack")} · ${DN.t("phase")} 5</span></div>
    </div>
    <p class="small muted" style="margin-top:8px">${DN.t("editor.timelineNote")}</p>`;
  host.querySelectorAll("[data-clip]").forEach((clip) => {
    clip.addEventListener("click", () => {
      ED.selectedSegmentId = clip.dataset.clip;
      const segment = segments.find((s) => s.id === clip.dataset.clip);
      if (segment) previewSegment(segment);
      renderEditList(); renderTimeline();
    });
  });
}

/* ---------- export ---------- */

function renderExportPanel() {
  const host = document.getElementById("export-panel");
  if (!host) return;
  const settings = ED.edit?.export || { format: "mp4", resolution: "source", aspect: "source", fps: 30, quality: "high" };
  const canExport = (ED.edit?.segments || []).length > 0;

  host.innerHTML = `
    <div class="card-head"><h2>${DN.t("editor.export")}</h2></div>
    <div class="row">
      <div class="field grow"><label>${DN.t("editor.format")}</label>
        <select class="select" data-export="format">
          ${["mp4", "mov", "webm"].map((value) => `<option value="${value}" ${settings.format === value ? "selected" : ""}>${value.toUpperCase()}</option>`).join("")}
        </select></div>
      <div class="field grow"><label>${DN.t("editor.resolution")}</label>
        <select class="select" data-export="resolution">
          ${["source", "720p", "1080p", "1440p", "4k"].map((value) => `<option value="${value}" ${settings.resolution === value ? "selected" : ""}>${value === "source" ? DN.t("editor.sourceSize") : value}</option>`).join("")}
        </select></div>
    </div>
    <div class="row" style="margin-top:10px">
      <div class="field grow"><label>${DN.t("editor.aspect")}</label>
        <select class="select" data-export="aspect">
          ${["source", "16:9", "9:16", "1:1", "4:5"].map((value) => `<option value="${value}" ${settings.aspect === value ? "selected" : ""}>${value === "source" ? DN.t("editor.sourceSize") : value}</option>`).join("")}
        </select></div>
      <div class="field grow"><label>${DN.t("editor.fps")}</label>
        <select class="select" data-export="fps">
          ${[24, 25, 30, 60].map((value) => `<option value="${value}" ${settings.fps === value ? "selected" : ""}>${value}</option>`).join("")}
        </select></div>
    </div>
    <div class="field" style="margin-top:10px"><label>${DN.t("editor.quality")}</label>
      <select class="select" data-export="quality">
        ${["standard", "high", "maximum"].map((value) => `<option value="${value}" ${settings.quality === value ? "selected" : ""}>${DN.t("editor.quality." + value)}</option>`).join("")}
      </select></div>
    <label class="check" style="margin-top:12px"><input type="checkbox" id="burn-captions" ${settings.burn_captions ? "checked" : ""}>
      <span>${DN.t("editor.burnCaptions")}</span></label>
    <div class="meta-grid" style="margin-top:12px">
      <div class="meta-cell"><span>${DN.t("editor.outputSize")}</span><strong>${ED.edit?.target_width ?? "—"}×${ED.edit?.target_height ?? "—"}</strong></div>
      <div class="meta-cell"><span>${DN.t("editor.estimatedSize")}</span><strong>~${DN.fmtBytes(ED.edit?.estimated_bytes || 0)}</strong></div>
    </div>
    <button class="btn btn-primary" id="start-export" style="margin-top:14px; width:100%" ${canExport ? "" : "disabled"}>
      ${DN.icon("export", 16)} ${DN.t("editor.startExport")}</button>
    ${canExport ? "" : `<p class="small muted" style="margin-top:8px">${DN.t("editor.needClips")}</p>`}
    <div id="job-panel" style="margin-top:14px"></div>`;

  host.querySelectorAll("[data-export]").forEach((select) => {
    select.addEventListener("change", () => updateExport({ [select.dataset.export]: select.value }));
  });
  const burn = host.querySelector("#burn-captions");
  if (burn) burn.addEventListener("change", () => updateExport({ burn_captions: burn.checked }));
  host.querySelector("#start-export").addEventListener("click", startExport);
  renderJobPanel();
}

function renderJobPanel() {
  const host = document.getElementById("job-panel");
  if (!host) return;
  const job = ED.jobs.find((j) => j.id === ED.activeJobId) || ED.jobs[0];
  if (!job) { host.innerHTML = ""; return; }
  const running = job.status === "running" || job.status === "queued";
  const percent = Math.round((job.progress || 0) * 100);
  host.innerHTML = `
    <div class="job">
      <div class="line"><span class="badge ${job.status === "done" ? "ok" : job.status === "failed" ? "err" : running ? "info" : "warn"}">${DN.t("job." + job.status)}</span>
        <span class="small muted" dir="auto">${DN.escapeHtml(job.output_name || "")}</span></div>
      ${running ? `<div class="meter" style="margin-top:8px"><span style="width:${percent}%"></span></div>
        <div class="line small muted"><span>${DN.t("editor.exporting")} ${percent}%</span><span>${DN.escapeHtml(job.message || "")}</span></div>
        <button class="btn btn-sm btn-danger" id="cancel-export" style="margin-top:8px">${DN.t("editor.cancelExport")}</button>` : ""}
      ${job.status === "done" ? `<div class="line" style="margin-top:8px">
          <a class="btn btn-sm btn-primary" href="${job.file_url || `/api/jobs/${job.id}/file`}">${DN.t("editor.download")}</a>
          <button class="btn btn-sm btn-ghost" id="preview-export">${DN.t("editor.playExport")}</button>
        </div>` : ""}
      ${job.status === "failed" && job.error ? `<pre class="error-box" dir="ltr">${DN.escapeHtml(job.error)}</pre>` : ""}
      ${job.status === "cancelled" ? `<p class="small muted">${DN.t("editor.cancelled")}</p>` : ""}
    </div>`;
  const cancel = host.querySelector("#cancel-export");
  if (cancel) cancel.addEventListener("click", cancelExport);
  const play = host.querySelector("#preview-export");
  if (play) play.addEventListener("click", () => playExport(job));
}

async function updateExport(patch) {
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/edit/export`, {
      method: "PUT",
      body: JSON.stringify({ ...(ED.edit?.export || {}), ...patch }),
    });
    ED.edit = data.edit;
    renderExportPanel();
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message);
  }
}

async function startExport() {
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/export`, { method: "POST" });
    ED.activeJobId = data.job.id;
    ED.jobs = [data.job, ...ED.jobs.filter((j) => j.id !== data.job.id)];
    renderJobPanel();
    pollJob(data.job.id);
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message, 9000);
  }
}

function pollJob(jobId) {
  clearInterval(ED.pollTimer);
  ED.pollTimer = setInterval(async () => {
    try {
      const job = await DN.api(`/api/jobs/${jobId}`);
      ED.jobs = [job, ...ED.jobs.filter((j) => j.id !== job.id)];
      ED.activeJobId = jobId;
      renderJobPanel();
      if (["done", "failed", "cancelled"].includes(job.status)) {
        clearInterval(ED.pollTimer);
        if (job.status === "done") DN.toast("ok", DN.t("editor.exportDone"), job.output_name);
        if (job.status === "failed") DN.toast("err", DN.t("editor.exportFailed"), job.error, 12000);
      }
    } catch (error) {
      clearInterval(ED.pollTimer);
    }
  }, 900);
}

async function cancelExport() {
  if (!ED.activeJobId) return;
  try {
    await DN.api(`/api/jobs/${ED.activeJobId}/cancel`, { method: "POST" });
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message);
  }
}

function playExport(job) {
  const stage = document.getElementById("stage");
  if (!stage) return;
  document.getElementById("transport")?.classList.add("hidden");
  stage.innerHTML = `<video id="player" src="${job.file_url || `/api/jobs/${job.id}/file`}" controls playsinline></video>`;
  const badge = document.getElementById("preview-badge");
  if (badge) badge.textContent = DN.t("editor.export");
}

function resumeActiveJob() {
  const running = ED.jobs.find((job) => job.status === "running" || job.status === "queued");
  if (running) {
    ED.activeJobId = running.id;
    renderJobPanel();
    pollJob(running.id);
  }
}

/* ---------- uploads, project save, asset delete ---------- */

function wireUpload() {
  const dropzone = document.getElementById("dropzone");
  const input = document.getElementById("file-input");
  const status = document.getElementById("upload-status");
  if (!dropzone) return;

  dropzone.addEventListener("click", () => input.click());
  input.addEventListener("change", () => { uploadFiles(input.files); input.value = ""; });
  ["dragenter", "dragover"].forEach((event) => dropzone.addEventListener(event, (e) => {
    e.preventDefault(); dropzone.classList.add("drag");
  }));
  ["dragleave", "drop"].forEach((event) => dropzone.addEventListener(event, (e) => {
    e.preventDefault(); dropzone.classList.remove("drag");
  }));
  dropzone.addEventListener("drop", (event) => uploadFiles(event.dataTransfer.files));

  async function uploadFiles(files) {
    if (!files || !files.length) return;
    for (const file of Array.from(files)) {
      status.classList.remove("hidden");
      status.innerHTML = `<div class="line"><span>${DN.t("editor.uploading")}: ${DN.escapeHtml(file.name)}</span><span id="up-pct">0%</span></div>
        <div class="meter"><span id="up-bar" style="width:0%"></span></div>
        <div class="small muted" id="up-bytes"></div>`;
      const pct = document.getElementById("up-pct");
      const bar = document.getElementById("up-bar");
      const bytes = document.getElementById("up-bytes");
      try {
        await new Promise((resolve, reject) => {
          DN.upload(ED.project.id, file, {
            onProgress: (ratio, loaded, total) => {
              const percent = Math.round(ratio * 100);
              pct.textContent = `${percent}%`;
              bar.style.width = `${percent}%`;
              bytes.textContent = `${DN.fmtBytes(loaded)} / ${DN.fmtBytes(total)}`;
            },
            onDone: resolve,
            onError: reject,
          });
        });
        status.innerHTML = `<div class="line"><span>${DN.t("editor.processing")}</span><span class="spinner"></span></div>`;
        DN.toast("ok", DN.t("editor.uploaded"), file.name);
        ED.project = await DN.api(`/api/projects/${ED.project.id}`);
        renderAssets();
        const newest = ED.project.assets[ED.project.assets.length - 1];
        if (newest) selectAsset(newest.id);
      } catch (error) {
        DN.toast("err", DN.t("common.error"), error.message, 9000);
      } finally {
        status.classList.add("hidden");
      }
    }
  }
}

async function saveProject() {
  const button = document.getElementById("save-project");
  button.disabled = true;
  try {
    ED.project = await DN.api(`/api/projects/${ED.project.id}`, {
      method: "PATCH",
      body: JSON.stringify({
        name: document.getElementById("pj-name").value.trim() || ED.project.name,
        project_type: document.getElementById("pj-type").value,
        aspect: document.getElementById("pj-aspect").value,
        language: document.getElementById("pj-language").value,
      }),
    });
    document.getElementById("page-title").textContent = ED.project.name;
    DN.toast("ok", DN.t("editor.saved"));
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message);
  } finally {
    button.disabled = false;
  }
}

async function deleteAsset(id) {
  if (!confirm(DN.t("editor.deleteAssetConfirm"))) return;
  try {
    await DN.api(`/api/assets/${id}`, { method: "DELETE" });
    ED.project = await DN.api(`/api/projects/${ED.project.id}`);
    await refreshEdit();
    if (ED.selectedAssetId === id) {
      ED.selectedAssetId = null;
      document.getElementById("stage").innerHTML = `<div class="placeholder">${DN.icon("film", 28)}<span>${DN.t("editor.selectAsset")}</span></div>`;
      document.getElementById("asset-details").innerHTML = "";
      document.getElementById("transport").classList.add("hidden");
    }
    renderAssets(); renderEditList(); renderTimeline(); renderExportPanel();
    DN.toast("ok", DN.t("editor.assetDeleted"));
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message);
  }
}

document.addEventListener("DOMContentLoaded", loadEditor);
document.addEventListener("dn:lang", () => {
  if (!ED.project) return;
  renderAssets(); renderSmart(); renderAudio(); renderCaptions(); renderAssistant(); renderEditList(); renderTimeline(); renderExportPanel();
});
