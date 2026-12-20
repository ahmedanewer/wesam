/* ---------- smart cuts (phase 4): real FFmpeg analysis, review, then apply ---------- */

function smartAssetNames() {
  const names = {};
  (ED.project.assets || []).forEach((asset) => { names[asset.id] = asset.original_name; });
  return names;
}

function renderSmart() {
  const host = document.getElementById("smart-card");
  if (!host) return;
  const S = ED.smart;
  const proposal = S.proposal;
  const names = smartAssetNames();
  const facts = Object.entries(S.facts || {});

  const factHtml = facts.length
    ? facts.map(([assetId, fact]) => {
        const name = `<strong dir="auto">${DN.escapeHtml(names[assetId] || assetId)}</strong>`;
        if (fact.error) {
          return `<div class="smart-fact"><span class="badge err">${DN.t("smart.failedShort")}</span>${name}
            <span class="small muted" dir="auto">${DN.escapeHtml(fact.error)}</span></div>`;
        }
        return `<div class="smart-fact">${name}
          <span class="badge">${DN.t("smart.silenceChip", { n: fact.silences, s: fact.silence_seconds })}</span>
          <span class="badge">${DN.t("smart.sceneChip", { n: fact.scenes })}</span>
          <span class="badge">${DN.t("smart.blackChip", { n: fact.black, s: fact.black_seconds })}</span>
          <span class="badge">${DN.fmtDuration(fact.duration)}</span></div>`;
      }).join("")
    : `<div class="empty small">${DN.t("smart.notAnalysed")}</div>`;

  const removed = proposal ? (proposal.removed || []) : [];
  const shown = removed.slice(0, 40);
  const review = proposal ? `
    <div class="smart-review">
      <div class="line"><strong>${DN.t("smart.review")}</strong>
        <span class="badge info" dir="auto">${DN.escapeHtml(proposal.label)}</span></div>
      <div class="line small muted">${DN.t("smart.keep", { before: DN.fmtDuration(proposal.before), after: DN.fmtDuration(proposal.after) })}</div>
      <div class="line small muted">${DN.t("smart.segments", { before: proposal.segments_before, after: proposal.segments_after })}</div>
      ${(proposal.steps || []).length ? `<ol class="plan-steps">${proposal.steps.map((step) => `<li dir="auto">${DN.escapeHtml(step)}</li>`).join("")}</ol>` : ""}
      ${shown.length ? `<div class="cut-list">${shown.map((row) => `<div class="cut-row">
          <span dir="auto">${DN.escapeHtml(names[row.asset_id] || row.asset_id)}</span>
          <span class="cut-time" dir="ltr">${DN.fmtDuration(row.start)} → ${DN.fmtDuration(row.end)}</span>
          <span class="badge">${DN.t("smart.cutChip", { s: row.duration })}</span>
        </div>`).join("")}${removed.length > shown.length ? `<div class="small muted">${DN.t("smart.more", { n: removed.length - shown.length })}</div>` : ""}</div>`
        : `<div class="line small muted">${DN.t("smart.keepsAll")}</div>`}
      <div class="row" style="margin-top:10px">
        <button class="btn btn-primary btn-sm" id="smart-apply" ${S.busy ? "disabled" : ""}>
          ${S.busy ? `<span class="spinner"></span>` : DN.icon("check", 15)} ${DN.t("smart.apply")}</button>
        <button class="btn btn-ghost btn-sm" id="smart-cancel" ${S.busy ? "disabled" : ""}>${DN.t("smart.cancel")}</button>
      </div>
    </div>` : "";

  host.innerHTML = `
    <div class="card-head">
      <h2>${DN.t("smart.title")}</h2>
      <div class="spacer"></div>
      <span class="badge info">${DN.t("smart.phase")}</span>
      <button class="btn btn-sm" id="smart-analyse" ${S.busy ? "disabled" : ""}>
        ${S.busy && S.analysing ? `<span class="spinner"></span>` : DN.icon("spark", 15)}
        ${facts.length ? DN.t("smart.reanalyse") : DN.t("smart.analyse")}</button>
    </div>
    <p class="small muted">${DN.t("smart.hint")}</p>
    <div class="smart-facts">${factHtml}</div>
    <div class="smart-actions">
      <button class="btn btn-sm" data-smart="silences" ${S.busy ? "disabled" : ""}>${DN.icon("audio", 15)} ${DN.t("smart.silences")}</button>
      <button class="btn btn-sm" data-smart="black" ${S.busy ? "disabled" : ""}>${DN.t("smart.black")}</button>
      <button class="btn btn-sm" data-smart="repeats" ${S.busy ? "disabled" : ""}>${DN.t("smart.repeats")}</button>
      <button class="btn btn-sm" data-smart="scenes" ${S.busy ? "disabled" : ""}>${DN.t("smart.scenes")}</button>
      <span class="smart-highlight">
        <input class="input input-sm" id="smart-seconds" type="number" min="2" max="3600" step="1"
               value="${S.highlightSeconds}" aria-label="${DN.t("smart.highlightsSeconds")}">
        <button class="btn btn-sm" data-smart="highlights" ${S.busy ? "disabled" : ""}>${DN.t("smart.highlights")}</button>
      </span>
    </div>
    ${S.busy && S.analysing ? `<div class="line small muted" style="margin-top:8px"><span class="spinner"></span> ${DN.t("smart.analysing")}</div>` : ""}
    ${S.error ? `<div class="alert err" style="margin-top:10px"><div>${DN.icon("alert")}</div>
        <div><strong>${DN.t("smart.failed")}</strong><br><span dir="auto">${DN.escapeHtml(S.error)}</span></div></div>` : ""}
    ${review}`;

  const analyse = document.getElementById("smart-analyse");
  if (analyse) analyse.addEventListener("click", () => analyseMedia(!!facts.length));
  host.querySelectorAll("[data-smart]").forEach((button) => {
    button.addEventListener("click", () => previewSmart(button.dataset.smart));
  });
  const seconds = document.getElementById("smart-seconds");
  if (seconds) seconds.addEventListener("change", () => {
    const value = Number(seconds.value);
    if (value >= 2) ED.smart.highlightSeconds = Math.round(value);
  });
  const apply = document.getElementById("smart-apply");
  if (apply) apply.addEventListener("click", applySmart);
  const cancel = document.getElementById("smart-cancel");
  if (cancel) cancel.addEventListener("click", () => { ED.smart.proposal = null; renderSmart(); });
}

async function analyseMedia(refresh) {
  const S = ED.smart;
  if (S.busy) return;
  S.busy = true;
  S.analysing = true;
  S.error = null;
  renderSmart();
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/analysis`, {
      method: "POST",
      body: JSON.stringify({ refresh: !!refresh }),
    });
    S.facts = data.assets || {};
  } catch (error) {
    S.error = error.message;
  } finally {
    S.busy = false;
    S.analysing = false;
    renderSmart();
  }
}

async function previewSmart(kind) {
  const S = ED.smart;
  if (S.busy) return;
  const body = { kind };
  if (kind === "highlights") {
    const value = Number(S.highlightSeconds);
    if (!value || value < 2) { DN.toast("warn", DN.t("smart.needSeconds")); return; }
    body.target_duration = value;
  }
  if (kind === "scenes" && ED.selectedSegmentId) body.segment_id = ED.selectedSegmentId;
  S.busy = true;
  S.analysing = true;
  S.error = null;
  S.proposal = null;
  renderSmart();
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/smart/preview`, {
      method: "POST",
      body: JSON.stringify(body),
    });
    S.proposal = data;
    S.facts = data.analysis || S.facts;
  } catch (error) {
    S.error = error.message;
  } finally {
    S.busy = false;
    S.analysing = false;
    renderSmart();
  }
}

async function applySmart() {
  const S = ED.smart;
  if (S.busy || !S.proposal) return;
  const body = { kind: S.proposal.kind };
  if (body.kind === "highlights") body.target_duration = S.highlightSeconds;
  if (body.kind === "scenes" && ED.selectedSegmentId) body.segment_id = ED.selectedSegmentId;
  S.busy = true;
  S.error = null;
  renderSmart();
  try {
    const data = await DN.api(`/api/projects/${ED.project.id}/smart/apply`, {
      method: "POST",
      body: JSON.stringify(body),
    });
    ED.edit = data.edit;
    S.proposal = null;
    S.facts = data.analysis || S.facts;
    await refreshEdit();
    renderSmart();
    renderEditList();
    renderTimeline();
    renderExportPanel();
    DN.toast("ok", DN.t("smart.applied"), `${DN.fmtDuration(data.before)} → ${DN.fmtDuration(data.after)}`);
  } catch (error) {
    S.error = error.message;
  } finally {
    S.busy = false;
    renderSmart();
  }
}
