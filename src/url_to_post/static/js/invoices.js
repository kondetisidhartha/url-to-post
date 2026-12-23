// Both invoice tabs. They share this code and differ in the method they send to the app.

import { $, request, show } from "./dom.js";
import { checkStatus, isBlocked, state, updateButtons } from "./status.js";

let method = "json-schema";

function money(amount, currency) {
  if (amount === null) return null;
  const number = amount.toLocaleString("en", { minimumFractionDigits: 2 });
  return currency ? `${number} ${currency}` : number;
}

export function showInvoices(saved) {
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

export function selectMethod(name) {
  if (state.isPublic) return; // The public page always shows its example.
  if (name !== method) {
    method = name;
    $("invoices").replaceChildren();
    if (!state.busy) showInvoiceErrors([]);
  }
  loadInvoices();
}

async function loadInvoices() {
  const requested = method;
  try {
    const saved = await request(`/api/invoices/${requested}`);
    // The user may have changed tabs while this was loading.
    if (requested === method) showInvoices(saved);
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
  if (isBlocked() || !files.length) return;
  const errors = [];
  const uploadMethod = method; // Stays the same if the user changes tabs meanwhile.
  state.busy = true;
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
      await request(`/api/invoices/${uploadMethod}`, { method: "POST", body });
      await loadInvoices();
    } catch (error) {
      errors.push(`${file.name}: ${error.message}`);
      showInvoiceErrors(errors);
    } finally {
      clearInterval(timer);
    }
  }
  show($("invoice-progress"), "");
  state.busy = false;
  await checkStatus();
}

$("open-upload").addEventListener("click", openUpload);
$("cancel-upload").addEventListener("click", () => $("upload").close());
$("files").addEventListener("change", () => {
  $("send-upload").disabled = !$("files").files.length;
});
$("upload-form").addEventListener("submit", uploadInvoices);
