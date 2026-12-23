// Starts the page and switches between tabs. Each tab has its own file.

import { $ } from "./dom.js";
import { EXAMPLE_INVOICE, EXAMPLE_POSTS } from "./examples.js";
import { openGuide } from "./guide.js";
import { loadInvoices, showInvoices } from "./invoices.js";
import { showResults } from "./posts.js";
import { checkStatus, state, togglePower, whenPublic } from "./status.js";

const TABS = {
  "#posts": ["Turn an article into posts for X", "Each post is backed by a quote from the source."],
  "#invoices": [
    "Get data from PDF invoices",
    "Values are checked against the PDF and saved on this computer.",
  ],
};

function showTab() {
  const tab = location.hash === "#invoices" ? "#invoices" : "#posts";
  [$("title").textContent, $("subtitle").textContent] = TABS[tab];
  $("posts-panel").hidden = tab !== "#posts";
  $("invoices-panel").hidden = tab !== "#invoices";
  for (const link of document.querySelectorAll(".tabs a")) {
    if (link.hash === tab) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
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
}

whenPublic(showPublicPage);
window.addEventListener("hashchange", showTab);
$("power").addEventListener("click", togglePower);
// The address can link straight to a tab, or to the instructions with #run.
showTab();
// Notice when Ollama is started or stopped somewhere else.
window.addEventListener("focus", () => state.busy || state.switching || state.isPublic || checkStatus());
checkStatus();
loadInvoices();
