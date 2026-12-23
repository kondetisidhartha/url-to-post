// The status bar: is the LLM ready, and the Start/Stop Ollama button.

import { $, request, show } from "./dom.js";

export const state = { ready: false, busy: false, switching: false, isPublic: false };

let onPublicPage = () => {};
export const whenPublic = (callback) => (onPublicPage = callback);

// Lets a tab update buttons that depend on more than the LLM.
let onButtonsChange = () => {};
export const whenButtonsChange = (callback) => (onButtonsChange = callback);

export const isBlocked = () => state.busy || state.switching || !state.ready;

export function updateButtons() {
  for (const button of document.querySelectorAll(".needs-llm")) button.disabled = isBlocked();
  $("power").disabled = state.busy || state.switching;
  onButtonsChange();
}

function showStatus(status) {
  state.ready = status.running && status.model_ready && !status.key_missing;
  $("llm-dot").className = `dot ${state.ready ? "ready" : "off"}`;
  const action = status.can_stop ? "stop" : "start";
  $("power").dataset.action = action;
  $("power").textContent = action === "stop" ? "Stop Ollama" : "Start Ollama";
  $("power").hidden = !(status.can_start || status.can_stop);
  updateButtons();
  if (state.ready) $("llm-text").textContent = `${status.model} is ready`;
  else if (status.key_missing) {
    $("llm-text").textContent = "API key missing. Add LLM_API_KEY to .env, then restart the app.";
  } else if (status.running) {
    $("llm-text").textContent = `Model missing. Run: ollama pull ${status.model}`;
  } else $("llm-text").textContent = "Ollama is not running";
}

export async function checkStatus() {
  try {
    showStatus(await request("/api/llm"));
  } catch (error) {
    // No API at this address means only the page is hosted, for example on Vercel.
    if (error.status === 404) return onPublicPage();
    state.ready = false;
    updateButtons();
    $("power").hidden = true;
    $("llm-dot").className = "dot off";
    $("llm-text").textContent = error.message;
  }
}

export async function togglePower() {
  const action = $("power").dataset.action;
  state.switching = true;
  updateButtons();
  $("llm-text").textContent = action === "stop" ? "Stopping Ollama…" : "Starting Ollama…";
  show($("llm-message"), "");
  let failure = "";
  try {
    await request(`/api/llm/${action}`, { method: "POST" });
  } catch (error) {
    failure = error.message;
  }
  state.switching = false;
  await checkStatus();
  show($("llm-message"), failure);
}
