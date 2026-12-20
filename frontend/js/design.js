/* The Noor layout pieces: a hero for the dashboard and a studio strip for the
   editor. They reuse the real data the page already loaded; nothing here fakes
   a value. */

const DESIGN = (() => {
  const hasDN = () => typeof DN !== "undefined";
  const esc = (value) => (hasDN() ? DN.escapeHtml(String(value ?? "")) : String(value ?? ""));
  const t = (key, vars) => (hasDN() ? DN.t(key, vars) : key);
  const icon = (name, size) => (hasDN() ? DN.icon(name, size) : "");

  function poster(project) {
    return project && project.poster_url
      ? `<img src="${esc(project.poster_url)}" alt="" loading="lazy">`
      : `<div class="hero-fallback">${icon("film", 46)}</div>`;
  }

  function dashboardHero(stats) {
    const projects = stats.recent_projects || [];
    const top = projects[0];
    const title = top ? top.name : t("dashboard.noProjects");
    const meta = top
      ? `<span>${esc(top.aspect)}</span><span>${t("projects.assets", { n: top.asset_count ?? 0 })}</span>
         <span>${hasDN() ? esc(DN.fmtDate(top.updated_at)) : ""}</span>`
      : `<span>${t("dashboard.sub")}</span>`;
    const actions = top
      ? `<a class="btn btn-primary hero-cta" href="editor.html?project=${esc(top.id)}">
           ${icon("play", 15)} ${t("nav.editor")}</a>
         <a class="btn btn-ghost" href="projects.html">${t("nav.projects")}</a>`
      : `<a class="btn btn-primary hero-cta" href="projects.html#new">${icon("plus", 15)} ${t("projects.new")}</a>`;
    return `<section class="hero" aria-label="${esc(title)}">
      <div class="hero-media">${poster(top)}<div class="hero-scrim"></div></div>
      <div class="hero-body">
        <span class="hero-eyebrow">${t("dashboard.recent")}</span>
        <h2 class="hero-title" dir="auto">${esc(title)}</h2>
        <div class="hero-meta">${meta}</div>
        <div class="hero-actions">${actions}</div>
      </div>
      <div class="hero-side">
        <div class="hero-figure"><span>${stats.projects}</span><small>${t("dashboard.projects")}</small></div>
        <div class="hero-figure"><span>${stats.videos}</span><small>${t("dashboard.videos")}</small></div>
        <div class="hero-figure"><span>${hasDN() ? DN.fmtBytes(stats.storage_bytes) : stats.storage_bytes}</span><small>${t("dashboard.storage")}</small></div>
      </div>
    </section>`;
  }

  function studioStrip(project, edit) {
    if (!project) return "";
    const duration = edit && hasDN() ? DN.fmtDuration(edit.total_duration) : "0:00";
    const clips = edit ? (edit.segments || []).length : 0;
    return `<section class="studio-strip">
      <div class="studio-id">
        <span class="studio-eyebrow">${t("editor.project")}</span>
        <h2 dir="auto">${esc(project.name)}</h2>
      </div>
      <div class="studio-facts">
        <div><small>${t("projects.aspect")}</small><strong>${esc(project.aspect)}</strong></div>
        <div><small>${t("editor.clips")}</small><strong>${clips}</strong></div>
        <div><small>${t("editor.total")}</small><strong class="mono">${duration}</strong></div>
        <div><small>${t("projects.language")}</small><strong>${project.language === "ar" ? "AR" : "EN"}</strong></div>
      </div>
    </section>`;
  }

  function mountDashboard(host, stats) {
    if (!host) return;
    host.querySelectorAll(".hero").forEach((node) => node.remove());
    host.insertAdjacentHTML("afterbegin", dashboardHero(stats));
  }

  function mountEditor(host, project, edit) {
    if (!host || !project) return;
    document.body.classList.add("studio-mode");
    host.querySelectorAll(".studio-strip").forEach((node) => node.remove());
    host.insertAdjacentHTML("afterbegin", studioStrip(project, edit));
  }

  return { mountDashboard, mountEditor };
})();

window.DESIGN = DESIGN;
