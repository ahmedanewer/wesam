/* Text overlays on the timeline: real titles rendered into the export. */

function overlayList() {
  return (ED.edit && ED.edit.overlays) || [];
}

function renderOverlays() {
  const host = document.getElementById("overlays-card");
  if (!host) return;
  const overlays = overlayList();
  host.innerHTML = `
    <div class="card-head">
      <h2>${DN.t("overlays.title")}</h2>
      <div class="spacer"></div>
      <span class="badge info">${DN.t("overlays.phase")}</span>
      <span class="badge">${DN.t("overlays.count", { n: overlays.length })}</span>
      <button class="btn btn-sm" id="overlay-add" ${ED.overlays.busy ? "disabled" : ""}>${DN.icon("plus", 14)} ${DN.t("overlays.add")}</button>
    </div>
    <p class="small muted">${DN.t("overlays.hint")}</p>
    ${overlays.length ? `<div class="overlay-list">
      ${overlays.map((overlay, index) => `
        <div class="overlay-row" data-overlay="${overlay.id}">
          <input class="input" dir="auto" data-field="text" data-index="${index}" value="${DN.escapeHtml(overlay.text)}" placeholder="${DN.t("overlays.text")}">
          <label class="mini"><span>${DN.t("overlays.from")}</span>
            <input class="input" type="number" min="0" step="0.1" data-field="start" data-index="${index}" value="${overlay.start}"></label>
          <label class="mini"><span>${DN.t("overlays.to")}</span>
            <input class="input" type="number" min="0" step="0.1" data-field="end" data-index="${index}" value="${overlay.end}"></label>
          <label class="mini"><span>${DN.t("overlays.position")}</span>
            <select class="select" data-field="position" data-index="${index}">
              ${["top", "middle", "bottom"].map((p) => `<option value="${p}" ${overlay.position === p ? "selected" : ""}>${DN.t("captions.pos." + p)}</option>`).join("")}
            </select></label>
          <label class="mini"><span>${DN.t("overlays.size")}</span>
            <input class="input" type="number" min="12" max="160" data-field="size" data-index="${index}" value="${overlay.size}"></label>
          <label class="mini"><span>${DN.t("overlays.colour")}</span>
            <input class="input" type="color" data-field="color" data-index="${index}" value="${DN.escapeHtml(overlay.color)}"></label>
          <button class="btn btn-sm btn-ghost" data-remove="${index}" title="${DN.t("common.delete")}">${DN.icon("trash", 13)}</button>
        </div>`).join("")}
    </div>` : `<div class="empty small">${DN.t("overlays.empty")}</div>`}
    ${ED.overlays.error ? `<div class="alert err" style="margin-top:10px"><div>${DN.icon("alert")}</div>
      <div dir="auto">${DN.escapeHtml(ED.overlays.error)}</div></div>` : ""}`;

  const add = document.getElementById("overlay-add");
  if (add) add.addEventListener("click", addOverlay);
  host.querySelectorAll("[data-field]").forEach((input) => {
    input.addEventListener("change", () => {
      const index = Number(input.dataset.index);
      const field = input.dataset.field;
      const overlay = overlayList()[index];
      if (!overlay) return;
      overlay[field] = field === "start" || field === "end" || field === "size" ? Number(input.value) : input.value;
      saveOverlays();
    });
  });
  host.querySelectorAll("[data-remove]").forEach((button) => {
    button.addEventListener("click", () => {
      overlayList().splice(Number(button.dataset.remove), 1);
      saveOverlays();
    });
  });
}

function addOverlay() {
  const start = Math.max(0, TL.playhead || 0);
  ED.edit.overlays = overlayList().concat([{
    id: `ovl_${Math.random().toString(36).slice(2, 10)}`,
    text: DN.t("overlays.newText"),
    start: Math.round(start * 10) / 10,
    end: Math.round((start + 3) * 10) / 10,
    position: "top",
    size: 56,
    color: "#FFFFFF",
    background: true,
  }]);
  renderOverlays();
  saveOverlays();
}

async function saveOverlays() {
  if (ED.overlays.busy) return;
  ED.overlays.busy = true;
  ED.overlays.error = null;
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/edit/overlays`, {
      method: "PUT",
      body: JSON.stringify({
        overlays: overlayList().map((overlay) => ({
          id: overlay.id,
          text: overlay.text,
          start: overlay.start,
          end: overlay.end,
          position: overlay.position,
          size: overlay.size,
          color: overlay.color,
          background: overlay.background,
        })),
      }),
    });
    ED.edit = data.edit;
    ED.canUndo = true;
  } catch (error) {
    ED.overlays.error = error.message;
  } finally {
    ED.overlays.busy = false;
    renderOverlays();
    renderTimeline();
  }
}
