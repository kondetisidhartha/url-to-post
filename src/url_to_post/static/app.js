const $ = (id) => document.getElementById(id);

// Page and article text is always set with textContent, never as HTML, because it is untrusted.
const show = (element, text) => {
  element.textContent = text;
  element.hidden = !text;
};

let ready = false;
let busy = false;
let switching = false;
let isPublic = false;

// Real answers from llama3.2:3b, shown where the page is hosted without the Python app.
const EXAMPLE_INVOICE = {
  filename: "01-office-supplies-us.pdf (sample with invented data)",
  invoice: {
    vendor: {
      name: "Maple & Finch Office Supply LLC",
      address: "480 Example Avenue, Suite 12\nPortland, OR 97200, USA",
      tax_id: "00-1234567",
    },
    customer: {
      name: "Harborview Dental Group",
      address: "15 Sample Street\nSeattle, WA 98100, USA",
      tax_id: "00-7654321",
    },
    invoice_number: "INV-2026-0417",
    date: "March 14, 2026",
    currency: null,
    subtotal: 1248.5,
    tax: 99.88,
    total_amount: 1348.38,
  },
  unverified: [],
};
const EXAMPLE = {
  source_title: "How to Do Great Work, by Paul Graham",
  model: "llama3.2:3b",
  attempts: 1,
  posts: [
    {
      text: "Curiosity, delight, and the desire to do something impressive are the three most powerful motives for doing great work.",
      length: 119,
      source_quote:
        "The three most powerful motives are curiosity, delight, and the desire to do something impressive.",
    },
    {
      text: "Educational systems often pretend it's easy to choose a field, but they expect you to commit to it long before you know what it's really like.",
      length: 142,
      source_quote:
        "The educational systems in most countries pretend it's easy. They expect you to commit to a field long before you could know what it's really like.",
    },
  ],
};

async function request(path, options) {
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Cannot reach the app. Check that it is still running.");
  }
  const data = await response.json().catch(() => ({}));
  if (response.ok) return data;
  // FastAPI returns a list for invalid input, and our own errors return a sentence.
  const detail = typeof data.detail === "string" ? data.detail : "That is not a valid URL.";
  const error = new Error(
    response.status >= 500 && !data.detail ? "Something went wrong." : detail,
  );
  error.status = response.status;
  throw error;
}

function updateButtons() {
  const blocked = busy || switching || !ready;
  $("generate").disabled = blocked;
  $("open-upload").disabled = blocked;
  $("power").disabled = busy || switching;
}

function showStatus(status) {
  ready = status.running && status.model_ready && !status.key_missing;
  $("llm-dot").className = `dot ${ready ? "ready" : "off"}`;
  const action = status.can_stop ? "stop" : "start";
  $("power").dataset.action = action;
  $("power").textContent = action === "stop" ? "Stop Ollama" : "Start Ollama";
  $("power").hidden = !(status.can_start || status.can_stop);
  updateButtons();
  if (ready) $("llm-text").textContent = `${status.model} is ready`;
  else if (status.key_missing) {
    $("llm-text").textContent = "API key missing. Add LLM_API_KEY to .env, then restart the app.";
  } else if (status.running) {
    $("llm-text").textContent = `Model missing. Run: ollama pull ${status.model}`;
  } else $("llm-text").textContent = "Ollama is not running";
}

async function checkStatus() {
  try {
    showStatus(await request("/api/llm"));
  } catch (error) {
    // No API at this address means only the page is hosted, for example on Vercel.
    if (error.status === 404) return showPublicPage();
    ready = false;
    updateButtons();
    $("power").hidden = true;
    $("llm-dot").className = "dot off";
    $("llm-text").textContent = error.message;
  }
}

function showPublicPage() {
  isPublic = true;
  $("llm").hidden = true;
  $("form").hidden = true;
  $("public").hidden = false;
  $("example-label").hidden = false;
  showResults(EXAMPLE, 2, 18);
  $("open-upload").hidden = true;
  $("invoices-heading").textContent = "Example result";
  showInvoices([EXAMPLE_INVOICE]);
}

function openGuide() {
  if (!$("guide").open) $("guide").showModal();
}

async function togglePower() {
  const action = $("power").dataset.action;
  switching = true;
  updateButtons();
  $("llm-text").textContent = action === "stop" ? "Stopping Ollama…" : "Starting Ollama…";
  show($("message"), "");
  let failure = "";
  try {
    await request(`/api/llm/${action}`, { method: "POST" });
  } catch (error) {
    failure = error.message;
  }
  switching = false;
  await checkStatus();
  show($("message"), failure);
}

async function copy(button, text) {
  try {
    await navigator.clipboard.writeText(text);
    button.textContent = "Copied";
  } catch {
    button.textContent = "Copy failed";
  }
  setTimeout(() => (button.textContent = "Copy"), 1500);
}

function showResults(result, requested, seconds) {
  $("source").textContent = result.source_title || "Generated posts";
  $("posts").replaceChildren(
    ...result.posts.map((post) => {
      const card = $("post-template").content.cloneNode(true);
      card.querySelector(".text").textContent = post.text;
      card.querySelector("blockquote").textContent = post.source_quote;
      card.querySelector(".count").textContent = `${post.length} / 280`;
      const button = card.querySelector("button");
      button.addEventListener("click", () => copy(button, post.text));
      return card;
    }),
  );
  const missing =
    result.posts.length < requested
      ? `Only ${result.posts.length} of ${requested} posts passed the checks. `
      : "";
  const attempts = result.attempts === 1 ? "1 attempt" : `${result.attempts} attempts`;
  $("details").textContent = `${missing}${result.model}, ${attempts}, ${seconds} seconds`;
  $("results").hidden = false;
}

async function generate(event) {
  event.preventDefault();
  if (busy || switching || !ready) return;
  let url = $("url").value.trim();
  if (!url) {
    show($("message"), "Enter an article URL.");
    $("url").focus();
    return;
  }
  if (!/^[a-z][a-z\d+.-]*:\/\//i.test(url)) url = `https://${url}`;

  const variants = Number($("variants").value);
  const started = Date.now();
  const elapsed = () => Math.round((Date.now() - started) / 1000);
  const tick = () => show($("progress"), `Reading the article and writing posts… ${elapsed()}s`);
  busy = true;
  updateButtons();
  $("results").hidden = true;
  show($("message"), "");
  tick();
  const timer = setInterval(tick, 1000);
  try {
    const result = await request("/api/posts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url, variants }),
    });
    showResults(result, variants, elapsed());
  } catch (error) {
    show($("message"), error.message);
  } finally {
    clearInterval(timer);
    show($("progress"), "");
    busy = false;
    await checkStatus();
  }
}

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

function money(amount, currency) {
  if (amount === null) return null;
  const number = amount.toLocaleString("en", { minimumFractionDigits: 2 });
  return currency ? `${number} ${currency}` : number;
}

function showInvoices(saved) {
  $("invoices-empty").hidden = saved.length > 0;
  $("invoices").replaceChildren(
    ...saved.map(({ filename, invoice, unverified }) => {
      const card = $("invoice-template").content.cloneNode(true);
      card.querySelector("h3").textContent = invoice.vendor.name || "Unknown vendor";
      card.querySelector(".file").textContent = filename;
      const rows = [
        ["Invoice number", invoice.invoice_number, "invoice_number"],
        ["Date", invoice.date, "date"],
        ["Total", money(invoice.total_amount, invoice.currency), "total_amount"],
        ["Subtotal", money(invoice.subtotal, invoice.currency), "subtotal"],
        ["Tax", money(invoice.tax, invoice.currency), "tax"],
        ["Vendor name", invoice.vendor.name, "vendor.name"],
        ["Vendor address", invoice.vendor.address, "vendor.address"],
        ["Vendor tax ID", invoice.vendor.tax_id, "vendor.tax_id"],
        ["Customer", invoice.customer.name, "customer.name"],
        ["Customer address", invoice.customer.address, "customer.address"],
        ["Customer tax ID", invoice.customer.tax_id, "customer.tax_id"],
      ];
      for (const [label, value, field] of rows) {
        const term = document.createElement("dt");
        const detail = document.createElement("dd");
        term.textContent = label;
        detail.textContent = value ?? "Not found";
        if (value === null) detail.className = "missing";
        if (unverified.includes(field)) {
          const warning = document.createElement("span");
          warning.className = "check";
          warning.textContent = "Does not match the PDF, please check";
          detail.append(warning);
        }
        card.querySelector("dl").append(term, detail);
      }
      return card;
    }),
  );
}

async function loadInvoices() {
  try {
    showInvoices(await request("/api/invoices"));
  } catch (error) {
    if (error.status !== 404) showInvoiceErrors([error.message]);
  }
}

function showInvoiceErrors(errors) {
  $("invoice-errors").hidden = errors.length === 0;
  $("invoice-errors").replaceChildren(
    ...errors.map((text) => Object.assign(document.createElement("li"), { textContent: text })),
  );
}

function openUpload() {
  $("upload-form").reset();
  $("send-upload").disabled = true;
  $("upload").showModal();
}

async function uploadInvoices() {
  const files = [...$("files").files];
  if (busy || switching || !ready || !files.length) return;
  const errors = [];
  busy = true;
  updateButtons();
  showInvoiceErrors(errors);
  // One at a time, because a local model can only work on one invoice.
  for (const [index, file] of files.entries()) {
    const started = Date.now();
    const tick = () => {
      const seconds = Math.round((Date.now() - started) / 1000);
      show(
        $("invoice-progress"),
        `Reading ${file.name} (${index + 1} of ${files.length})… ${seconds}s`,
      );
    };
    tick();
    const timer = setInterval(tick, 1000);
    try {
      const body = new FormData();
      body.append("file", file);
      await request("/api/invoices", { method: "POST", body });
      await loadInvoices();
    } catch (error) {
      errors.push(`${file.name}: ${error.message}`);
      showInvoiceErrors(errors);
    } finally {
      clearInterval(timer);
    }
  }
  show($("invoice-progress"), "");
  busy = false;
  await checkStatus();
}

$("form").addEventListener("submit", generate);
$("open-upload").addEventListener("click", openUpload);
$("cancel-upload").addEventListener("click", () => $("upload").close());
$("files").addEventListener("change", () => {
  $("send-upload").disabled = !$("files").files.length;
});
$("upload-form").addEventListener("submit", uploadInvoices);
window.addEventListener("hashchange", showTab);
$("power").addEventListener("click", togglePower);
$("open-guide").addEventListener("click", openGuide);
$("public-guide").addEventListener("click", openGuide);
$("close-guide").addEventListener("click", () => $("guide").close());
// A click outside the dialog's content lands on the dialog element itself.
$("guide").addEventListener("click", (event) => event.target === $("guide") && $("guide").close());
for (const command of document.querySelectorAll(".command")) {
  const button = command.querySelector("button");
  button.addEventListener("click", () => copy(button, command.querySelector("code").textContent));
}
// The address can link straight to a tab, or to the instructions with #run.
showTab();
// Notice when Ollama is started or stopped somewhere else.
window.addEventListener("focus", () => busy || switching || isPublic || checkStatus());
checkStatus();
loadInvoices();
