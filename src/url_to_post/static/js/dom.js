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

const jsonOptions = (body) => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const postJson = (path, body) => request(path, jsonOptions(body));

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

// Returns the response, or throws an error with a message for the user.
async function send(path, options) {
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Cannot reach the app. Check that it is still running.");
  }
  if (response.ok) return response;
  const data = await response.json().catch(() => ({}));
  // FastAPI returns a list for invalid input, and our own errors return a sentence.
  const detail = typeof data.detail === "string" ? data.detail : "That is not a valid URL.";
  const error = new Error(
    response.status >= 500 && !data.detail ? "Something went wrong." : detail,
  );
  error.status = response.status;
  throw error;
}

export async function request(path, options) {
  const response = await send(path, options);
  const isImage = response.headers.get("content-type")?.startsWith("image/");
  return isImage ? response.blob() : response.json().catch(() => ({}));
}

// Reads one JSON object per line, and passes each one on as soon as it arrives.
export async function streamJson(path, body, onEvent) {
  const response = await send(path, jsonOptions(body));
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  for (;;) {
    let chunk;
    try {
      chunk = await reader.read();
    } catch {
      throw new Error("The connection to the app was lost.");
    }
    if (chunk.done) return;
    const lines = (buffer + chunk.value).split("\n");
    buffer = lines.pop(); // The last line may not be complete yet.
    for (const line of lines) onEvent(JSON.parse(line));
  }
}
