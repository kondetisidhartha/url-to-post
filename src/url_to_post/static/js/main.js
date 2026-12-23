// Starts the page and switches between tabs. Each tab has its own file.

import { $ } from "./dom.js";
import { EXAMPLE_DESCRIPTION, EXAMPLE_INVOICE, EXAMPLE_POSTS, EXAMPLE_WORKFLOW } from "./examples.js";
import { openGuide } from "./guide.js";
import { loadImageStatus, showPublicImages } from "./images.js";
import { selectMethod, showInvoices } from "./invoices.js";
import { showResults } from "./posts.js";
import { checkStatus, state, togglePower, whenPublic } from "./status.js";
import { showPublicWorkflow } from "./workflow.js";

const TABS = {
  "#posts": {
    title: "Turn an article into posts for X",
    subtitle: "Each post is backed by a quote from the source.",
  },
  "#invoices-json": {
    title: "Read invoices with a JSON Schema",
    subtitle: "Structured output by hand: my own schema and a plain HTTP request.",
    method: "json-schema",
  },
  "#invoices-pydantic": {
    title: "Read invoices with Pydantic",
    subtitle: "Structured output with a Python class and the OpenAI SDK.",
    method: "pydantic",
  },
  "#images": {
    title: "Turn an article into an image",
    subtitle: "One model describes the picture, you approve it, and another model draws it.",
  },
  "#control-flow": {
    title: "Turn an outline into an article and more",
    subtitle: "One workflow with sequential, repeated, conditional and parallel steps.",
  },
};

function showTab() {
  const hash = location.hash in TABS ? location.hash : "#posts";
  const tab = TABS[hash];
  $("title").textContent = tab.title;
  $("subtitle").textContent = tab.subtitle;
  $("posts-panel").hidden = hash !== "#posts";
  $("invoices-panel").hidden = !tab.method;
  $("images-panel").hidden = hash !== "#images";
  $("workflow-panel").hidden = hash !== "#control-flow";
  for (const notes of document.querySelectorAll(".notes")) notes.hidden = notes.dataset.tab !== hash;
  for (const link of document.querySelectorAll(".tabs a")) {
    if (link.hash === hash) {
      link.setAttribute("aria-current", "page");
      // On a phone the tabs do not all fit, so bring the chosen one into view.
      link.scrollIntoView({ block: "nearest", inline: "center" });
    } else link.removeAttribute("aria-current");
  }
  // Both invoice tabs share one panel, which shows the results of the chosen method.
  if (tab.method) selectMethod(tab.method);
  if (hash === "#images") loadImageStatus();
  if (location.hash === "#run") openGuide();
}

function showPublicPage() {
  state.isPublic = true;
  $("llm").hidden = true;
  $("form").hidden = true;
  $("public").hidden = false;
  $("example-label").hidden = false;
  showResults(EXAMPLE_POSTS, 2, 18);
  $("open-upload").hidden = true;
  $("invoices-heading").textContent = "Example result";
  showInvoices([EXAMPLE_INVOICE]);
  showPublicImages(EXAMPLE_DESCRIPTION);
  showPublicWorkflow(EXAMPLE_WORKFLOW);
}

whenPublic(showPublicPage);
window.addEventListener("hashchange", showTab);
$("power").addEventListener("click", togglePower);
// The address can link straight to a tab, or to the instructions with #run.
showTab();
// Notice when Ollama is started or stopped somewhere else.
window.addEventListener("focus", () => state.busy || state.switching || state.isPublic || checkStatus());
checkStatus();
