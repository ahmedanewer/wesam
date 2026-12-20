/* Projects page: list, create, duplicate, delete. */

let PROJECTS = [];

async function loadProjects() {
  const host = document.getElementById("projects-body");
  try {
    const data = await DN.api("/api/projects");
    PROJECTS = data.projects;
    renderProjects();
  } catch (error) {
    host.innerHTML = `<div class="alert err"><div>${DN.icon("alert")}</div><div>${DN.escapeHtml(error.message)}</div></div>`;
  }
}

function renderProjects() {
  const host = document.getElementById("projects-body");
  if (!host) return;
  const query = (document.getElementById("project-search")?.value || "").toLowerCase().trim();
  const list = PROJECTS.filter((p) => !query || p.name.toLowerCase().includes(query));
  const counter = document.getElementById("projects-count");
  if (counter) counter.textContent = DN.t("projects.count", { n: PROJECTS.length });

  host.innerHTML = `<div class="project-grid">
    <div class="new-card" onclick="openNewProject()">
      ${DN.icon("plus", 26)}<strong>${DN.t("projects.new")}</strong>
      <span class="small">${DN.t("projects.sub")}</span>
    </div>
    ${list.map(projectTile).join("")}
  </div>`;
}

function projectTile(project) {
  const poster = project.poster_url ? `<img src="${project.poster_url}" alt="">` : DN.icon("film", 26);
  return `<div class="card project-card">
    <div class="project-poster" onclick="location.href='editor.html?project=${project.id}'">
      ${poster}<span class="badge">${DN.t("type." + project.project_type)}</span>
    </div>
    <div class="project-body">
      <h3 class="truncate" dir="auto" title="${DN.escapeHtml(project.name)}">${DN.escapeHtml(project.name)}</h3>
      <div class="project-meta">
        <span>${project.aspect}</span>
        <span>${DN.t("projects.assets", { n: project.asset_count ?? 0 })}</span>
        <span>${DN.fmtBytes(project.total_bytes || 0)}</span>
      </div>
      <div class="project-meta"><span>${DN.fmtDate(project.updated_at)}</span></div>
    </div>
    <div class="project-actions">
      <button class="btn btn-sm btn-primary" onclick="location.href='editor.html?project=${project.id}'">${DN.t("common.open")}</button>
      <button class="btn btn-sm btn-ghost" onclick="duplicateProject('${project.id}')">${DN.t("common.duplicate")}</button>
      <button class="btn btn-sm btn-danger" onclick="deleteProject('${project.id}')">${DN.t("common.delete")}</button>
    </div>
  </div>`;
}

function openNewProject() {
  const existing = document.getElementById("new-project-modal");
  if (existing) existing.remove();
  const modal = document.createElement("div");
  modal.className = "modal-backdrop";
  modal.id = "new-project-modal";
  modal.innerHTML = `
    <div class="modal">
      <h2>${DN.t("projects.new")}</h2>
      <div class="field">
        <label>${DN.t("projects.name")}</label>
        <input class="input" id="np-name" maxlength="120" placeholder="${DN.t("projects.namePlaceholder")}">
      </div>
      <div class="field">
        <label>${DN.t("projects.type")}</label>
        <div class="type-pills" id="np-type">
          ${["general", "advertisement", "social", "educational", "documentary"].map((type, index) =>
            `<button class="type-pill ${index === 0 ? "active" : ""}" data-type="${type}">${DN.t("type." + type)}</button>`).join("")}
        </div>
      </div>
      <div class="row">
        <div class="field grow">
          <label>${DN.t("projects.aspect")}</label>
          <select class="select" id="np-aspect">
            <option value="16:9">16:9</option><option value="9:16">9:16</option>
            <option value="1:1">1:1</option><option value="4:5">4:5</option>
          </select>
        </div>
        <div class="field grow">
          <label>${DN.t("projects.language")}</label>
          <select class="select" id="np-language">
            <option value="ar">العربية</option><option value="en">English</option>
          </select>
        </div>
      </div>
      <div class="modal-actions">
        <button class="btn btn-ghost" onclick="document.getElementById('new-project-modal').remove()">${DN.t("common.cancel")}</button>
        <button class="btn btn-primary" id="np-create">${DN.t("projects.create")}</button>
      </div>
    </div>`;
  document.body.appendChild(modal);
  modal.querySelectorAll(".type-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      modal.querySelectorAll(".type-pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
    });
  });
  modal.querySelector("#np-create").addEventListener("click", createProject);
  modal.querySelector("#np-name").addEventListener("keydown", (event) => {
    if (event.key === "Enter") createProject();
  });
  modal.querySelector("#np-name").focus();
  modal.addEventListener("click", (event) => { if (event.target === modal) modal.remove(); });
}

async function createProject() {
  const name = document.getElementById("np-name").value.trim();
  if (!name) { DN.toast("warn", DN.t("projects.name")); return; }
  const projectType = document.querySelector("#np-type .type-pill.active")?.dataset.type || "general";
  const button = document.getElementById("np-create");
  button.disabled = true;
  button.innerHTML = `<span class="spinner"></span>`;
  try {
    const project = await DN.api("/api/projects", {
      method: "POST",
      body: JSON.stringify({
        name,
        project_type: projectType,
        aspect: document.getElementById("np-aspect").value,
        language: document.getElementById("np-language").value,
      }),
    });
    DN.toast("ok", DN.t("projects.created"), name);
    location.href = `editor.html?project=${project.id}`;
  } catch (error) {
    button.disabled = false;
    button.textContent = DN.t("projects.create");
    DN.toast("err", DN.t("common.error"), error.message);
  }
}

async function duplicateProject(id) {
  try {
    await DN.api(`/api/projects/${id}/duplicate`, { method: "POST" });
    DN.toast("ok", DN.t("projects.duplicated"));
    loadProjects();
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message);
  }
}

async function deleteProject(id) {
  if (!confirm(DN.t("projects.deleteConfirm"))) return;
  try {
    await DN.api(`/api/projects/${id}`, { method: "DELETE" });
    DN.toast("ok", DN.t("projects.deleted"));
    loadProjects();
  } catch (error) {
    DN.toast("err", DN.t("common.error"), error.message);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  loadProjects();
  document.getElementById("project-search")?.addEventListener("input", renderProjects);
  if (location.hash === "#new") openNewProject();
});
document.addEventListener("dn:lang", () => { renderProjects(); });
