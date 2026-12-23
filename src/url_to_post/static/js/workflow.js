// Control flow tab. Draws a timeline from the events that the workflow sends while it runs.

import { $, copy, show, startTimer, streamJson } from "./dom.js";
import { checkStatus, isBlocked, state, updateButtons } from "./status.js";

const MIN_OUTLINE = 20;
let steps = new Map();
let now = 0;

function clear() {
  steps = new Map();
  now = 0;
  $("timeline").replaceChildren();
  $("workflow-results").replaceChildren();
}

function drawBars() {
  for (const { item, start, end } of steps.values()) {
    const bar = item.querySelector(".bar");
    const total = Math.max(now, 0.1);
    bar.style.marginLeft = `${(start / total) * 98}%`;
    bar.style.width = `${(((end ?? now) - start) / total) * 98}%`;
    item.querySelector(".step-time").textContent =
      end === undefined ? "running…" : `${start.toFixed(1)}s to ${end.toFixed(1)}s`;
  }
}

function addResult(title, text) {
  const card = $("result-template").content.cloneNode(true);
  card.querySelector("h3").textContent = title;
  card.querySelector(".text").textContent = text ?? "This step failed. See the steps above.";
  const button = card.querySelector("button");
  button.hidden = !text;
  if (text) {
    card.querySelector(".count").textContent = `${text.split(/\s+/).length} words`;
    button.addEventListener("click", () => copy(button, text));
  }
  $("workflow-results").append(card);
}

export function showEvent(event) {
  now = event.at;
  $("workflow-run").hidden = false;
  if (event.type === "started") {
    const item = $("step-template").content.cloneNode(true).querySelector("li");
    item.querySelector(".pattern").textContent = event.pattern;
    item.querySelector(".step-title").textContent = event.title;
    $("timeline").append(item);
    steps.set(event.step, { item, start: event.at });
  } else if (event.type === "result") {
    addResult("Article", event.article);
    addResult("LinkedIn post", event.linkedin_post);
    addResult("Picture description", event.picture);
  } else if (event.step) {
    const step = steps.get(event.step);
    step.end = event.at;
    step.item.querySelector(".step-text").textContent = event.text;
    step.item.classList.toggle("failed", event.type === "failed");
  }
  drawBars();
}

export function showPublicWorkflow(events) {
  $("workflow-form").hidden = true;
  $("workflow-heading").textContent = "Example run";
  events.forEach(showEvent);
}

async function run(event) {
  event.preventDefault();
  if (isBlocked()) return;
  const outline = $("outline").value.trim();
  if (outline.length < MIN_OUTLINE) {
    show($("workflow-message"), "Write an outline first, with one point per line.");
    $("outline").focus();
    return;
  }
  state.busy = true;
  updateButtons();
  show($("workflow-message"), "");
  clear();
  const stopTimer = startTimer($("workflow-progress"), "Running the workflow");
  let ended = false;
  try {
    await streamJson("/api/workflow", { outline }, (item) => {
      showEvent(item);
      // A failure without a step number ends the whole workflow.
      if (item.type === "failed" && !item.step) show($("workflow-message"), item.text);
      if (item.type === "result" || (item.type === "failed" && !item.step)) ended = true;
    });
    if (!ended) throw new Error("The workflow stopped early. Check that the app is running.");
  } catch (error) {
    show($("workflow-message"), error.message);
  } finally {
    stopTimer();
    state.busy = false;
    await checkStatus();
  }
}

$("workflow-form").addEventListener("submit", run);
