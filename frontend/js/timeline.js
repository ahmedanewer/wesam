/* Interactive timeline: ruler, drag to trim, drag to reorder, scrub, zoom,
   and real lanes for video, captions and music. Time runs left to right. */

const TL = {
  pps: 48,          // pixels per second
  minPps: 10,
  maxPps: 220,
  playhead: 0,
  drag: null,
  boundPlayer: false,
};

function tlSegments() {
  return (ED.edit && ED.edit.segments) || [];
}

function tlTotal() {
  return Math.max(0.5, (ED.edit && ED.edit.total_duration) || 0);
}

function tlTickStep(pps) {
  const steps = [0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600];
  return steps.find((step) => step * pps >= 58) || 600;
}

function tlTimeAt(px) {
  return Math.max(0, px / TL.pps);
}

function tlSeek(timelineTime) {
  const segments = tlSegments();
  const target = segments.find((s) => timelineTime >= s.offset && timelineTime < s.offset + s.output_duration)
    || segments[segments.length - 1];
  if (!target) return;
  const sourceTime = target.start + (timelineTime - target.offset) * (target.speed || 1);
  TL.playhead = Math.min(timelineTime, tlTotal());
  if (ED.selectedSegmentId !== target.id) {
    ED.selectedSegmentId = target.id;
    renderEditList();
  }
  const asset = (ED.project.assets || []).find((a) => a.id === target.asset_id);
  if (asset && ED.selectedAssetId !== asset.id) selectAsset(asset.id);
  const player = document.getElementById("player");
  if (player) {
    const apply = () => { player.currentTime = Math.max(0, Math.min(sourceTime, asset ? asset.duration : sourceTime)); };
    if (player.readyState >= 1) apply();
    else player.addEventListener("loadedmetadata", apply, { once: true });
  }
  positionPlayhead();
}

function positionPlayhead() {
  const line = document.getElementById("tl-playhead");
  if (!line) return;
  line.style.left = `${TL.playhead * TL.pps}px`;
  const readout = document.getElementById("tl-readout");
  if (readout && DN) readout.textContent = DN.fmtDuration(TL.playhead);
}

function timelineFromSource(assetId, sourceTime) {
  for (const segment of tlSegments()) {
    if (segment.asset_id !== assetId) continue;
    if (sourceTime >= segment.start - 0.01 && sourceTime <= segment.start + segment.source_duration + 0.01) {
      return segment.offset + Math.max(0, (sourceTime - segment.start)) / (segment.speed || 1);
    }
  }
  return null;
}

function renderTimeline() {
  const host = document.getElementById("timeline-card");
  if (!host) return;
  const segments = tlSegments();
  const total = tlTotal();
  const width = Math.max(320, total * TL.pps + 24);
  const step = tlTickStep(TL.pps);
  const ticks = [];
  for (let time = 0; time <= total + step; time += step) {
    ticks.push(`<span class="tl-tick" style="left:${time * TL.pps}px"><i></i>${DN.fmtDuration(time)}</span>`);
  }

  const clips = segments.map((segment, index) => {
    const left = segment.offset * TL.pps;
    const clipWidth = Math.max(14, segment.output_duration * TL.pps);
    return `<div class="tl-clip ${ED.selectedSegmentId === segment.id ? "active" : ""} ${segment.missing ? "missing" : ""}"
        data-clip="${segment.id}" data-index="${index}"
        style="left:${left}px; width:${clipWidth}px"
        title="${DN.escapeHtml(segment.asset_name)} · ${DN.fmtDuration(segment.start)} → ${DN.fmtDuration(segment.end)}">
        <span class="tl-handle tl-handle-start" data-handle="start"></span>
        <span class="tl-clip-body"><span class="truncate">${DN.escapeHtml(segment.asset_name)}</span>
          <small dir="ltr">${DN.fmtDuration(segment.output_duration)}</small></span>
        <span class="tl-handle tl-handle-end" data-handle="end"></span>
      </div>`;
  }).join("");

  const track = ED.captions && ED.captions.track;
  const cues = [];
  if (track && track.cues && track.cues.length) {
    for (const cue of track.cues) {
      const start = timelineFromSource(track.source_asset_id, cue.start);
      const end = timelineFromSource(track.source_asset_id, cue.end);
      if (start === null || end === null) continue;
      cues.push(`<div class="tl-cue" style="left:${start * TL.pps}px; width:${Math.max(8, (end - start) * TL.pps)}px"
        title="${DN.escapeHtml(cue.text)}"><span class="truncate">${DN.escapeHtml(cue.text)}</span></div>`);
    }
  }

  const audio = (ED.edit && ED.edit.audio) || {};
  const musicAsset = audio.music_asset_id
    ? (ED.project.assets || []).find((a) => a.id === audio.music_asset_id)
    : null;
  const music = musicAsset
    ? `<div class="tl-music" style="left:0px; width:${total * TL.pps}px" title="${DN.escapeHtml(musicAsset.original_name)}">
         <span class="truncate">${DN.escapeHtml(musicAsset.original_name)} · ${Math.round((audio.music_volume || 0) * 100)}%${audio.music_ducking ? " · ducking" : ""}</span></div>`
    : `<span class="tl-empty">${DN.t("editor.emptyTrack")}</span>`;

  host.innerHTML = `
    <div class="card-head">
      <h2>${DN.t("editor.timeline")}</h2>
      <div class="spacer"></div>
      <span class="badge" id="tl-readout">${DN.fmtDuration(TL.playhead)}</span>
      <span class="badge">${DN.fmtDuration(total)}</span>
      <div class="tl-zoom">
        <button class="btn btn-sm btn-icon" id="tl-zoom-out" title="${DN.t("timeline.zoomOut")}">−</button>
        <input type="range" id="tl-zoom" min="${TL.minPps}" max="${TL.maxPps}" value="${TL.pps}" aria-label="${DN.t("timeline.zoom")}">
        <button class="btn btn-sm btn-icon" id="tl-zoom-in" title="${DN.t("timeline.zoomIn")}">+</button>
        <button class="btn btn-sm btn-ghost" id="tl-fit">${DN.t("timeline.fit")}</button>
      </div>
    </div>
    <div class="tl-shell">
      <div class="tl-ruler" id="tl-ruler" style="width:${width}px">${ticks.join("")}</div>
      <div class="tl-tracks">
        <div class="tl-row">
          <div class="tl-label">${DN.t("editor.track.video")}</div>
          <div class="tl-lane" id="lane-video" style="width:${width}px">${clips || `<span class="tl-empty">${DN.t("editor.emptyTrack")}</span>`}</div>
        </div>
        <div class="tl-row">
          <div class="tl-label">${DN.t("editor.track.text")}</div>
          <div class="tl-lane tl-lane-cues" id="lane-captions" style="width:${width}px">${cues.join("") || `<span class="tl-empty">${DN.t("timeline.noCaptions")}</span>`}</div>
        </div>
        <div class="tl-row">
          <div class="tl-label">${DN.t("editor.track.audio")}</div>
          <div class="tl-lane tl-lane-music" id="lane-music" style="width:${width}px">${music}</div>
        </div>
        <div class="tl-playhead" id="tl-playhead" style="left:${TL.playhead * TL.pps}px"></div>
      </div>
    </div>
    <p class="small muted" style="margin-top:8px">${DN.t("timeline.hint")}</p>`;

  positionPlayhead();
  wireTimeline();
  bindTimelinePlayer();
}

function wireTimeline() {
  const zoom = document.getElementById("tl-zoom");
  if (zoom) zoom.addEventListener("input", () => { TL.pps = Number(zoom.value); renderTimeline(); });
  const zoomIn = document.getElementById("tl-zoom-in");
  if (zoomIn) zoomIn.addEventListener("click", () => { TL.pps = Math.min(TL.maxPps, TL.pps * 1.4); renderTimeline(); });
  const zoomOut = document.getElementById("tl-zoom-out");
  if (zoomOut) zoomOut.addEventListener("click", () => { TL.pps = Math.max(TL.minPps, TL.pps / 1.4); renderTimeline(); });
  const fit = document.getElementById("tl-fit");
  if (fit) fit.addEventListener("click", () => {
    const lane = document.getElementById("lane-video");
    const width = lane ? lane.parentElement.clientWidth - 120 : 900;
    TL.pps = Math.max(TL.minPps, Math.min(TL.maxPps, width / tlTotal()));
    renderTimeline();
  });

  const scrub = (event) => {
    const lane = document.getElementById("lane-video");
    if (!lane) return;
    const rect = lane.getBoundingClientRect();
    tlSeek(tlTimeAt(event.clientX - rect.left));
  };
  const ruler = document.getElementById("tl-ruler");
  if (ruler) {
    ruler.addEventListener("pointerdown", (event) => {
      ruler.setPointerCapture(event.pointerId);
      scrub(event);
      const move = (e) => scrub(e);
      const up = () => {
        ruler.removeEventListener("pointermove", move);
        ruler.removeEventListener("pointerup", up);
      };
      ruler.addEventListener("pointermove", move);
      ruler.addEventListener("pointerup", up);
    });
  }

  document.querySelectorAll(".tl-clip").forEach((clip) => {
    const segmentId = clip.dataset.clip;
    const segment = tlSegments().find((s) => s.id === segmentId);
    if (!segment) return;

    clip.querySelectorAll(".tl-handle").forEach((handle) => {
      handle.addEventListener("pointerdown", (event) => {
        event.stopPropagation();
        event.preventDefault();
        handle.setPointerCapture(event.pointerId);
        TL.drag = {
          kind: "trim",
          edge: handle.dataset.handle,
          segmentId,
          startX: event.clientX,
          original: { start: segment.start, end: segment.end },
          el: clip,
        };
      });
    });

    clip.addEventListener("pointerdown", (event) => {
      if (event.target.classList.contains("tl-handle")) return;
      TL.drag = {
        kind: "move",
        segmentId,
        index: Number(clip.dataset.index),
        startX: event.clientX,
        moved: false,
        el: clip,
      };
    });

    clip.addEventListener("click", (event) => {
      if (event.target.classList.contains("tl-handle")) return;
      ED.selectedSegmentId = segmentId;
      previewSegment({ asset_id: segment.asset_id, start: segment.start, end: segment.end });
      renderEditList(); renderTimeline();
    });
  });

  document.addEventListener("pointermove", tlPointerMove);
  document.addEventListener("pointerup", tlPointerUp);
}

function tlPointerMove(event) {
  const drag = TL.drag;
  if (!drag) return;
  const dx = event.clientX - drag.startX;
  if (drag.kind === "move") {
    if (Math.abs(dx) > 6) drag.moved = true;
    if (drag.el) drag.el.style.transform = `translateX(${dx}px)`;
    return;
  }
  if (drag.kind === "trim") {
    const delta = dx / TL.pps;
    const segment = tlSegments().find((s) => s.id === drag.segmentId);
    if (!segment) return;
    const sourceDuration = segment.source_duration;
    if (drag.edge === "start") {
      const nextStart = Math.max(0, Math.min(drag.original.start + delta, drag.original.end - 0.2));
      const change = nextStart - segment.start;
      segment.start = nextStart;
      segment.source_duration = Math.max(0.2, sourceDuration - change);
      drag.el.style.left = `${segment.offset * TL.pps}px`;
      drag.el.style.width = `${Math.max(14, (segment.source_duration / (segment.speed || 1)) * TL.pps)}px`;
    } else {
      const nextEnd = Math.max(drag.original.start + 0.2, drag.original.end + delta);
      const change = nextEnd - segment.end;
      segment.end = nextEnd;
      segment.source_duration = Math.max(0.2, sourceDuration + change);
      drag.el.style.width = `${Math.max(14, (segment.source_duration / (segment.speed || 1)) * TL.pps)}px`;
    }
  }
}

async function tlPointerUp(event) {
  const drag = TL.drag;
  TL.drag = null;
  document.removeEventListener("pointermove", tlPointerMove);
  if (!drag) return;
  const segments = tlSegments();

  if (drag.kind === "trim") {
    const segment = segments.find((s) => s.id === drag.segmentId);
    if (!segment) return;
    const changed = Math.abs(segment.start - drag.original.start) > 0.02 || Math.abs(segment.end - drag.original.end) > 0.02;
    if (!changed) { renderTimeline(); return; }
    try {
      await DN.api(`/api/projects/${ED.project.id}/edit/segments/${segment.id}`, {
        method: "PATCH",
        body: JSON.stringify({ start: Number(segment.start.toFixed(3)), end: Number(segment.end.toFixed(3)) }),
      });
      await refreshEdit();
      DN.toast("ok", DN.t("timeline.trimmed"));
    } catch (error) {
      DN.toast("err", DN.t("common.error"), error.message, 8000);
      await refreshEdit();
    }
    renderTimeline(); renderEditList(); renderExportPanel();
    return;
  }

  if (drag.kind === "move") {
    if (!drag.moved) { renderTimeline(); return; }
    const lane = document.getElementById("lane-video");
    const rect = lane.getBoundingClientRect();
    const dropTime = tlTimeAt(event.clientX - rect.left);
    const targetIndex = segments.findIndex((s) => dropTime < s.offset + s.output_duration / 2);
    const from = drag.index;
    let to = targetIndex === -1 ? segments.length - 1 : targetIndex;
    if (to === from) { renderTimeline(); return; }
    const order = segments.map((s) => s.id);
    const [moved] = order.splice(from, 1);
    order.splice(to, 0, moved);
    try {
      await DN.api(`/api/projects/${ED.project.id}/edit/reorder`, {
        method: "POST",
        body: JSON.stringify({ order }),
      });
      await refreshEdit();
      DN.toast("ok", DN.t("timeline.reordered"));
    } catch (error) {
      DN.toast("err", DN.t("common.error"), error.message, 8000);
      await refreshEdit();
    }
    renderTimeline(); renderEditList(); renderExportPanel();
  }
}

function bindTimelinePlayer() {
  const player = document.getElementById("player");
  if (!player || TL.boundPlayer) return;
  TL.boundPlayer = true;
  player.addEventListener("timeupdate", () => {
    const asset = (ED.project.assets || []).find((a) => a.id === ED.selectedAssetId);
    if (!asset) return;
    const position = timelineFromSource(asset.id, player.currentTime);
    if (position === null) return;
    TL.playhead = Math.min(position, tlTotal());
    positionPlayhead();
  });
  player.addEventListener("seeked", () => {
    const asset = (ED.project.assets || []).find((a) => a.id === ED.selectedAssetId);
    if (!asset) return;
    const position = timelineFromSource(asset.id, player.currentTime);
    if (position === null) return;
    TL.playhead = position;
    positionPlayhead();
  });
}
