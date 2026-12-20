/* Dashboard: real counts, recent projects, AI status, activity. */

async function loadDashboard() {
  const body = document.getElementById("dashboard-body");
  try {
    const stats = await DN.api("/api/stats");
    const health = await DN.api("/api/health");
    const diskUsedPct = stats.disk_total_bytes ? Math.min(100, (stats.storage_bytes / stats.disk_total_bytes) * 100) : 0;

    body.innerHTML = `
      <div class="grid grid-4">
        ${statCard("folder", DN.t("dashboard.projects"), stats.projects, DN.t("dashboard.processing") + ": " + DN.t("dashboard.none"))}
        ${statCard("film", DN.t("dashboard.videos"), stats.videos, DN.t("projects.assets", { n: stats.assets }))}
        ${statCard("disk", DN.t("dashboard.storage"), DN.fmtBytes(stats.storage_bytes), DN.fmtBytes(stats.disk_free_bytes) + " " + DN.t("dashboard.free"))}
        ${statCard("key", DN.t("dashboard.providers"), stats.providers, stats.providers ? DN.t("settings.keyStored") : DN.t("settings.keyMissing"))}
      </div>

      <div class="grid" style="grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); align-items: start;">
        <div class="card">
          <div class="card-head">
            <h2>${DN.t("dashboard.recent")}</h2>
            <div class="spacer"></div>
            <button class="btn btn-sm btn-ghost" onclick="location.href='projects.html'">${DN.t("nav.projects")}</button>
          </div>
          <div id="recent-projects"></div>
        </div>
        <div style="display:flex; flex-direction:column; gap:16px;">
          <div class="card">
            <div class="card-head"><h2>${DN.t("dashboard.ai")}</h2></div>
            <div id="ai-status"></div>
          </div>
          <div class="card">
            <div class="card-head"><h2>${DN.t("dashboard.disk")}</h2></div>
            <div class="stat">
              <div class="meter"><span style="width:${diskUsedPct.toFixed(1)}%"></span></div>
              <div class="stat-sub">${DN.fmtBytes(stats.storage_bytes)} ${DN.t("dashboard.used")} · ${DN.fmtBytes(stats.disk_free_bytes)} ${DN.t("dashboard.free")}</div>
            </div>
            <div class="alert info" style="margin-top:12px;">
              <div>${DN.icon("spark")}</div>
              <div>FFmpeg: ${health.ffmpeg ? DN.escapeHtml(health.ffmpeg_version) : DN.t("status.missing")}</div>
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head"><h2>${DN.t("dashboard.activity")}</h2></div>
        <div id="activity-list"></div>
      </div>`;

    if (window.DESIGN) DESIGN.mountDashboard(body, stats);

    const recent = document.getElementById("recent-projects");
    if (!stats.recent_projects.length) {
      recent.innerHTML = `<div class="empty">${DN.icon("folder")}<strong>${DN.t("dashboard.noProjects")}</strong>
        <button class="btn btn-primary btn-sm" onclick="location.href='projects.html#new'">${DN.t("projects.new")}</button></div>`;
    } else {
      recent.innerHTML = `<div class="project-grid">${stats.recent_projects.map(projectCard).join("")}</div>`;
    }

    const ai = document.getElementById("ai-status");
    if (!stats.ai.length) {
      ai.innerHTML = `<div class="alert warn"><div>${DN.icon("alert")}</div><div>${DN.t("dashboard.noProviders")}</div></div>
        <button class="btn btn-sm" style="margin-top:12px;" onclick="location.href='settings.html'">${DN.t("dashboard.openSettings")}</button>`;
    } else {
      ai.innerHTML = stats.ai.map((row) => `
        <div class="list-row">
          <div class="meta"><strong>${DN.escapeHtml(row.provider)}</strong><span>${DN.escapeHtml(row.model || "—")} · ${DN.escapeHtml(row.purpose)}</span></div>
          <div class="spacer"></div>
          ${row.last_test_ok === null ? `<span class="badge">${DN.t("settings.never")}</span>`
            : row.last_test_ok ? `<span class="badge ok"><span class="dot"></span>OK</span>`
            : `<span class="badge err"><span class="dot"></span>${DN.t("settings.testFail")}</span>`}
        </div>`).join("");
    }

    const activity = document.getElementById("activity-list");
    activity.innerHTML = stats.activity.length
      ? stats.activity.map((row) => `<div class="activity-row">
          <span class="badge info">${DN.escapeHtml(row.action)}</span>
          <span class="truncate" dir="auto">${DN.escapeHtml(row.detail || "")}</span>
          <span class="when">${DN.fmtDate(row.created_at)}</span>
        </div>`).join("")
      : `<div class="empty">${DN.t("dashboard.noActivity")}</div>`;
  } catch (error) {
    body.innerHTML = `<div class="alert err"><div>${DN.icon("alert")}</div><div>${DN.escapeHtml(error.message)}</div></div>`;
  }
}

function statCard(iconName, label, value, sub) {
  return `<div class="card stat-card">
    <div class="stat-icon">${DN.icon(iconName, 17)}</div>
    <div class="stat-label">${label}</div>
    <div class="stat-value">${value}</div>
    <div class="stat-sub">${sub || ""}</div>
  </div>`;
}

function projectCard(project) {
  const poster = project.poster_url ? `<img src="${project.poster_url}" alt="">` : DN.icon("film", 26);
  return `<div class="card project-card" onclick="location.href='editor.html?project=${project.id}'">
    <div class="project-poster">${poster}<span class="badge">${DN.t("type." + project.project_type)}</span></div>
    <div class="project-body">
      <h3 class="truncate" dir="auto">${DN.escapeHtml(project.name)}</h3>
      <div class="project-meta">
        <span>${project.aspect}</span>
        <span>${DN.t("projects.assets", { n: project.asset_count ?? 0 })}</span>
        <span>${DN.fmtDate(project.updated_at)}</span>
      </div>
    </div>
  </div>`;
}

document.addEventListener("DOMContentLoaded", loadDashboard);
document.addEventListener("dn:lang", loadDashboard);
