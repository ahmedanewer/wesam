/* Captions: real transcription on this machine, editable lines, SRT, burn-in. */

function renderCaptions() {
  const host = document.getElementById("captions-card");
  if (!host) return;
  const C = ED.captions;
  const track = C.track;
  const cues = track ? track.cues || [] : [];
  const summary = track && track.summary ? track.summary : null;
  const running = C.job && (C.job.status === "queued" || C.job.status === "running");

  const cueRows = cues.map((cue, index) => `
    <div class="cue-row" data-cue="${index}">
      <span class="cue-time mono" dir="ltr">${DN.fmtDuration(cue.start)} → ${DN.fmtDuration(cue.end)}</span>
      <input class="input cue-text" dir="auto" value="${DN.escapeHtml(cue.text)}" data-cue-index="${index}">
      <button class="btn btn-sm btn-ghost cue-play" data-play="${index}" title="${DN.t("captions.play")}">${DN.icon("play", 13)}</button>
      <button class="btn btn-sm btn-ghost cue-del" data-del="${index}" title="${DN.t("common.delete")}">${DN.icon("trash", 13)}</button>
    </div>`).join("");

  host.innerHTML = `
    <div class="card-head">
      <h2>${DN.t("captions.title")}</h2>
      <div class="spacer"></div>
      <span class="badge info">${DN.t("captions.phase")}</span>
      <span class="badge">${summary ? DN.t("captions.lines", { n: summary.cues }) : DN.t("captions.none")}</span>
    </div>
    <p class="small muted">${DN.t("captions.hint")}</p>

    <div class="captions-controls">
      <label class="field"><span>${DN.t("captions.model")}</span>
        <select class="select" id="caption-model">
          ${["tiny", "base", "small", "medium"].map((m) =>
            `<option value="${m}" ${C.model === m ? "selected" : ""}>${m}</option>`).join("")}
        </select></label>
      <label class="field"><span>${DN.t("captions.language")}</span>
        <select class="select" id="caption-language">
          <option value="" ${C.language === "" ? "selected" : ""}>${DN.t("captions.auto")}</option>
          <option value="ar" ${C.language === "ar" ? "selected" : ""}>العربية</option>
          <option value="en" ${C.language === "en" ? "selected" : ""}>English</option>
        </select></label>
      <button class="btn btn-primary btn-sm" id="caption-transcribe" ${running ? "disabled" : ""}>
        ${running ? `<span class="spinner"></span>` : DN.icon("captions", 15)}
        ${cues.length ? DN.t("captions.again") : DN.t("captions.start")}</button>
      ${cues.length ? `<a class="btn btn-sm" href="/api/projects/${ED.project.id}/captions.srt">${DN.t("captions.downloadSrt")}</a>` : ""}
      ${cues.length ? `<button class="btn btn-sm btn-ghost" id="caption-clear">${DN.t("captions.clear")}</button>` : ""}
    </div>

    ${running ? `<div class="upload-progress" style="margin-top:12px">
        <div class="line"><span>${DN.escapeHtml(C.job.message || DN.t("captions.working"))}</span>
          <span>${Math.round((C.job.progress || 0) * 100)}%</span></div>
        <div class="meter"><span style="width:${Math.round((C.job.progress || 0) * 100)}%"></span></div>
        <button class="btn btn-sm btn-danger" id="caption-stop">${DN.t("captions.stop")}</button>
      </div>` : ""}

    ${C.error ? `<div class="alert err" style="margin-top:10px"><div>${DN.icon("alert")}</div>
        <div><strong>${DN.t("captions.failed")}</strong><br><span dir="auto">${DN.escapeHtml(C.error)}</span></div></div>` : ""}

    ${track && cues.length ? `
      <div class="captions-grid">
        <div class="cue-list">${cueRows}</div>
        <div class="caption-style">
          <div class="line small muted">${DN.t("captions.style")}</div>
          <label class="field"><span>${DN.t("captions.size")}</span>
            <input class="input" type="number" id="caption-size" min="12" max="160" value="${track.style.size}"></label>
          <label class="field"><span>${DN.t("captions.position")}</span>
            <select class="select" id="caption-position">
              ${["bottom", "middle", "top"].map((p) =>
                `<option value="${p}" ${track.style.position === p ? "selected" : ""}>${DN.t("captions.pos." + p)}</option>`).join("")}
            </select></label>
          <label class="field"><span>${DN.t("captions.colour")}</span>
            <input class="input" type="color" id="caption-colour" value="${DN.escapeHtml(track.style.color)}"></label>
          <label class="field"><span>${DN.t("captions.outline")}</span>
            <input class="input" type="number" id="caption-outline" min="0" max="8" step="0.2" value="${track.style.outline}"></label>
          <label class="check"><input type="checkbox" id="caption-background" ${track.style.background ? "checked" : ""}>
            <span>${DN.t("captions.background")}</span></label>
          <div class="line small muted">${DN.t("captions.burnHint")}</div>
        </div>
      </div>` : ""}
  `;

  const transcribe = document.getElementById("caption-transcribe");
  if (transcribe) transcribe.addEventListener("click", startTranscription);
  const model = document.getElementById("caption-model");
  if (model) model.addEventListener("change", () => { ED.captions.model = model.value; });
  const language = document.getElementById("caption-language");
  if (language) language.addEventListener("change", () => { ED.captions.language = language.value; });
  const stop = document.getElementById("caption-stop");
  if (stop) stop.addEventListener("click", stopTranscription);
  const clear = document.getElementById("caption-clear");
  if (clear) clear.addEventListener("click", clearCaptions);

  host.querySelectorAll(".cue-text").forEach((input) => {
    input.addEventListener("change", () => {
      const index = Number(input.dataset.cueIndex);
      ED.captions.track.cues[index].text = input.value;
      saveCues();
    });
  });
  host.querySelectorAll(".cue-del").forEach((button) => {
    button.addEventListener("click", () => {
      ED.captions.track.cues.splice(Number(button.dataset.del), 1);
      saveCues();
    });
  });
  host.querySelectorAll(".cue-play").forEach((button) => {
    button.addEventListener("click", () => {
      const cue = ED.captions.track.cues[Number(button.dataset.play)];
      if (cue && ED.selectedAssetId) previewSegment({ asset_id: ED.selectedAssetId, start: cue.start, end: cue.end });
    });
  });

  ["caption-size", "caption-outline"].forEach((id) => {
    const input = document.getElementById(id);
    if (input) input.addEventListener("change", () => saveStyle({
      size: Number(document.getElementById("caption-size").value),
      outline: Number(document.getElementById("caption-outline").value),
    }));
  });
  const position = document.getElementById("caption-position");
  if (position) position.addEventListener("change", () => saveStyle({ position: position.value }));
  const colour = document.getElementById("caption-colour");
  if (colour) colour.addEventListener("change", () => saveStyle({ color: colour.value }));
  const background = document.getElementById("caption-background");
  if (background) background.addEventListener("change", () => saveStyle({ background: background.checked }));
}

async function loadCaptions() {
  if (!ED.project) return;
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/captions`);
    ED.captions.track = data.captions;
  } catch (error) {
    ED.captions.error = error.message;
  }
  renderCaptions();
}

async function startTranscription() {
  const C = ED.captions;
  if (C.busy) return;
  C.busy = true;
  C.error = null;
  renderCaptions();
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/transcribe`, {
      method: "POST",
      body: JSON.stringify({ model: C.model, language: C.language || null }),
    });
    C.job = data.job;
    C.busy = false;
    renderCaptions();
    pollTranscription(data.job.id);
  } catch (error) {
    C.busy = false;
    C.error = error.message;
    renderCaptions();
  }
}

function pollTranscription(jobId) {
  clearTimeout(ED.captions.timer);
  const tick = async () => {
    try {
      const job = await DN.api(`/api/jobs/${jobId}`);
      ED.captions.job = job;
      if (job.status === "queued" || job.status === "running") {
        renderCaptions();
        ED.captions.timer = setTimeout(tick, 700);
        return;
      }
      if (job.status === "done") {
        await loadCaptions();
        DN.toast("ok", DN.t("captions.done"), job.output_name || "");
      } else {
        ED.captions.error = job.error || DN.t("captions.failed");
        renderCaptions();
      }
    } catch (error) {
      ED.captions.error = error.message;
      renderCaptions();
    }
  };
  tick();
}

async function stopTranscription() {
  if (!ED.captions.job) return;
  try {
    await DN.api(`/api/jobs/${ED.captions.job.id}/cancel`, { method: "POST" });
  } catch (error) {
    ED.captions.error = error.message;
    renderCaptions();
  }
}

async function saveCues() {
  const C = ED.captions;
  if (!C.track) return;
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/captions`, {
      method: "PUT",
      body: JSON.stringify({
        cues: C.track.cues.map((cue) => ({ start: cue.start, end: cue.end, text: cue.text })),
        style: C.track.style,
        language: C.track.language,
      }),
    });
    C.track = data.captions;
    C.error = null;
  } catch (error) {
    C.error = error.message;
  }
  renderCaptions();
}

async function saveStyle(patch) {
  const C = ED.captions;
  if (!C.track) return;
  C.track.style = { ...C.track.style, ...patch };
  await saveCues();
}

async function clearCaptions() {
  const C = ED.captions;
  if (!window.confirm(DN.t("captions.clearConfirm"))) return;
  try {
    await DN.api(`/api/projects/${ED.project.id}/captions`, { method: "DELETE" });
    C.track = null;
    C.error = null;
  } catch (error) {
    C.error = error.message;
  }
  renderCaptions();
}
