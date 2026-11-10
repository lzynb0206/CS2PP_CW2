"use strict";
const byId = (id) => document.getElementById(id);
let logUrl = null;
let revision = 0;
function clearResult() {
  byId("qr-image").hidden = true;
  byId("qr-image").removeAttribute("src");
  byId("download").hidden = true;
  byId("download").removeAttribute("href");
  byId("placeholder").hidden = false;
  byId("trace-section").hidden = true;
  byId("trace").textContent = "";
  byId("download-log").removeAttribute("href");
  if (logUrl) URL.revokeObjectURL(logUrl);
  logUrl = null;
}
byId("text").addEventListener("input", () => {
  revision++;
  clearResult();
  byId("status").textContent = "Text changed. Generate a new code.";
  byId("status").className = "";
});
byId("clear").addEventListener("click", () => {
  revision++;
  clearResult();
  byId("text").value = "";
  byId("status").textContent = "Cleared. Ready when you are.";
  byId("status").className = "";
  byId("text").focus();
});
byId("qr-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const thisRequest = ++revision;
  clearResult();
  byId("generate").disabled = true;
  byId("status").textContent = "Generating…";
  byId("status").className = "";
  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({text: byId("text").value}),
    });
    const data = await response.json();
    if (thisRequest !== revision) return;
    if (data.log) {
      byId("trace").textContent = data.log;
      byId("trace-section").hidden = false;
      logUrl = URL.createObjectURL(new Blob([data.log], {type: "text/plain;charset=utf-8"}));
      byId("download-log").href = logUrl;
    }
    if (!response.ok) throw new Error(data.error || "Generation failed.");
    const imageUrl = "data:image/png;base64," + data.png;
    byId("qr-image").src = imageUrl;
    byId("qr-image").hidden = false;
    byId("placeholder").hidden = true;
    byId("download").href = imageUrl;
    byId("download").hidden = false;
    byId("status").textContent = `Ready to scan. ${data.byte_count} / 17 bytes used.`;
  } catch (error) {
    if (thisRequest !== revision) return;
    byId("status").textContent = error instanceof TypeError ? "Cannot reach the local app. Check that Python is still running." : error.message;
    byId("status").className = "error";
  } finally {
    byId("generate").disabled = false;
  }
});
