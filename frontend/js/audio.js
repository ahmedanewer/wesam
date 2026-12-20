/* Audio studio: cleanup on the clips, one music bed with ducking and fades. */

function audioAssets() {
  return (ED.project.assets || []).filter((asset) => asset.has_audio);
}

function renderAudio() {
  const host = document.getElementById("audio-card");
  if (!host) return;
  const audio = (ED.edit && ED.edit.audio) || {};
  const music = audioAssets();
  const selected = audio.music_asset_id || "";
  const busy = ED.audio.busy;

  host.innerHTML = `
    <div class="card-head">
      <h2>${DN.t("audio.title")}</h2>
      <div class="spacer"></div>
      <span class="badge info">${DN.t("audio.phase")}</span>
      ${audio.denoise || audio.normalize ? `<span class="badge ok"><span class="dot"></span>${DN.t("audio.cleanupOn")}</span>` : ""}
      ${selected ? `<span class="badge">${DN.t("audio.musicOn")}</span>` : ""}
    </div>
    <p class="small muted">${DN.t("audio.hint")}</p>

    <div class="audio-grid">
      <div class="audio-block">
        <div class="line"><strong>${DN.t("audio.cleanup")}</strong></div>
        <label class="check"><input type="checkbox" id="audio-denoise" ${audio.denoise ? "checked" : ""} ${busy ? "disabled" : ""}>
          <span>${DN.t("audio.denoise")}</span></label>
        <label class="field" style="max-width:180px"><span>${DN.t("audio.strength")}</span>
          <input class="input" type="number" id="audio-strength" min="1" max="40" value="${audio.denoise_strength ?? 12}" ${busy ? "disabled" : ""}></label>
        <label class="check"><input type="checkbox" id="audio-normalize" ${audio.normalize ? "checked" : ""} ${busy ? "disabled" : ""}>
          <span>${DN.t("audio.normalize")}</span></label>
        <div class="line small muted">${DN.t("audio.normalizeHint")}</div>
      </div>

      <div class="audio-block">
        <div class="line"><strong>${DN.t("audio.music")}</strong></div>
        <label class="field"><span>${DN.t("audio.track")}</span>
          <select class="select" id="audio-music" ${busy ? "disabled" : ""}>
            <option value="">${DN.t("audio.none")}</option>
            ${music.map((asset) => `<option value="${asset.id}" ${selected === asset.id ? "selected" : ""}>
              ${DN.escapeHtml(asset.original_name)} · ${DN.fmtDuration(asset.duration)}</option>`).join("")}
          </select></label>
        ${selected ? `
          <label class="field"><span>${DN.t("audio.volume")}: <strong id="audio-volume-value">${Math.round((audio.music_volume ?? 0.22) * 100)}%</strong></span>
            <input type="range" id="audio-volume" min="0" max="100" step="1" value="${Math.round((audio.music_volume ?? 0.22) * 100)}" ${busy ? "disabled" : ""}></label>
          <label class="check"><input type="checkbox" id="audio-ducking" ${audio.music_ducking ? "checked" : ""} ${busy ? "disabled" : ""}>
            <span>${DN.t("audio.ducking")}</span></label>
          <div class="row">
            <label class="field grow"><span>${DN.t("audio.fadeIn")}</span>
              <input class="input" type="number" id="audio-fade-in" min="0" max="10" step="0.1" value="${audio.music_fade_in ?? 0.8}" ${busy ? "disabled" : ""}></label>
            <label class="field grow"><span>${DN.t("audio.fadeOut")}</span>
              <input class="input" type="number" id="audio-fade-out" min="0" max="10" step="0.1" value="${audio.music_fade_out ?? 1.4}" ${busy ? "disabled" : ""}></label>
          </div>
          <button class="btn btn-sm btn-ghost" id="audio-music-remove" ${busy ? "disabled" : ""}>${DN.t("audio.remove")}</button>`
        : `<div class="line small muted">${music.length ? DN.t("audio.pickHint") : DN.t("audio.noAudioFiles")}</div>`}
      </div>
    </div>
    ${ED.audio.error ? `<div class="alert err" style="margin-top:10px"><div>${DN.icon("alert")}</div>
      <div><span dir="auto">${DN.escapeHtml(ED.audio.error)}</span></div></div>` : ""}
  `;

  const patch = (body) => updateAudio(body);
  const denoise = document.getElementById("audio-denoise");
  if (denoise) denoise.addEventListener("change", () => patch({ denoise: denoise.checked }));
  const strength = document.getElementById("audio-strength");
  if (strength) strength.addEventListener("change", () => patch({ denoise_strength: Number(strength.value) || 12 }));
  const normalize = document.getElementById("audio-normalize");
  if (normalize) normalize.addEventListener("change", () => patch({ normalize: normalize.checked }));
  const musicSelect = document.getElementById("audio-music");
  if (musicSelect) musicSelect.addEventListener("change", () => patch({ music_asset_id: musicSelect.value || null }));
  const volume = document.getElementById("audio-volume");
  if (volume) {
    volume.addEventListener("input", () => {
      const label = document.getElementById("audio-volume-value");
      if (label) label.textContent = `${volume.value}%`;
    });
    volume.addEventListener("change", () => patch({ music_volume: Number(volume.value) / 100 }));
  }
  const ducking = document.getElementById("audio-ducking");
  if (ducking) ducking.addEventListener("change", () => patch({ music_ducking: ducking.checked }));
  const fadeIn = document.getElementById("audio-fade-in");
  if (fadeIn) fadeIn.addEventListener("change", () => patch({ music_fade_in: Number(fadeIn.value) || 0 }));
  const fadeOut = document.getElementById("audio-fade-out");
  if (fadeOut) fadeOut.addEventListener("change", () => patch({ music_fade_out: Number(fadeOut.value) || 0 }));
  const remove = document.getElementById("audio-music-remove");
  if (remove) remove.addEventListener("click", () => patch({ music_asset_id: null }));
}

async function updateAudio(body) {
  if (ED.audio.busy) return;
  ED.audio.busy = true;
  ED.audio.error = null;
  renderAudio();
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/edit/audio`, {
      method: "PUT",
      body: JSON.stringify(body),
    });
    ED.edit = data.edit;
    ED.canUndo = true;
  } catch (error) {
    ED.audio.error = error.message;
  } finally {
    ED.audio.busy = false;
    renderAudio();
    renderEditList();
    renderExportPanel();
  }
}
