// Small helpers shared by every tab.

export const $ = (id) => document.getElementById(id);

// Text is always set with textContent, never as HTML, because articles and PDFs are untrusted.
export const show = (element, text) => {
  element.textContent = text;
  element.hidden = !text;
};

export async function copy(button, text) {
  try {
    await navigator.clipboard.writeText(text);
    button.textContent = "Copied";
  } catch {
    button.textContent = "Copy failed";
  }
  setTimeout(() => (button.textContent = "Copy"), 1500);
}

export const postJson = (path, body) =>
  request(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

// People often leave out https://, so add it.
export function readUrl(input) {
  const url = input.value.trim();
  return !url || /^[a-z][a-z\d+.-]*:\/\//i.test(url) ? url : `https://${url}`;
}

// Shows the text with a running number of seconds. Call the result to stop.
export function startTimer(element, text) {
  const started = Date.now();
  const elapsed = () => Math.round((Date.now() - started) / 1000);
  const tick = () => show(element, `${text}… ${elapsed()}s`);
  tick();
  const timer = setInterval(tick, 1000);
  return () => {
    clearInterval(timer);
    show(element, "");
    return elapsed();
  };
}

export async function request(path, options) {
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Cannot reach the app. Check that it is still running.");
  }
  if (response.ok && response.headers.get("content-type")?.startsWith("image/")) {
    return response.blob();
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
