/* Real uploads with XHR so the progress bar shows actual bytes sent. */

DN.upload = function upload(projectId, file, { onProgress, onDone, onError } = {}) {
  const form = new FormData();
  form.append("file", file, file.name);
  const xhr = new XMLHttpRequest();
  xhr.open("POST", `/api/projects/${encodeURIComponent(projectId)}/assets`);
  xhr.upload.addEventListener("progress", (event) => {
    if (event.lengthComputable && onProgress) onProgress(event.loaded / event.total, event.loaded, event.total);
  });
  xhr.addEventListener("load", () => {
    let payload = null;
    try { payload = JSON.parse(xhr.responseText || "{}"); } catch { payload = { error: xhr.responseText }; }
    if (xhr.status >= 200 && xhr.status < 300) {
      if (onDone) onDone(payload);
    } else if (onError) {
      onError(new Error(payload.error || payload.detail || `HTTP ${xhr.status}`));
    }
  });
  xhr.addEventListener("error", () => onError && onError(new Error(DN.t("error.network"))));
  xhr.addEventListener("abort", () => onError && onError(new Error("Upload cancelled")));
  xhr.send(form);
  return xhr;
};
